import requests

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from chat.models import OutboxEvent


MAX_ATTEMPTS = 8
REQUEST_TIMEOUT = 20


class Command(BaseCommand):
    help = 'Deliver pending outbox events to n8n.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=20)

    def handle(self, *args, **options):
        limit = max(1, options['limit'])
        now = timezone.now()

        # Recover events left PROCESSING by a crashed dispatcher.
        stale_before = now - timedelta(minutes=2)

        OutboxEvent.objects.filter(
            status='PROCESSING',
            updated_at__lt=stale_before
        ).update(status='PENDING', next_attempt_at=now)

        delivered = 0
        failed = 0

        for _ in range(limit):
            with transaction.atomic():
                event = (
                    OutboxEvent.objects
                    .select_for_update(skip_locked=True)
                    .filter(
                        status='PENDING',
                        next_attempt_at__lte=timezone.now()
                    )
                    .order_by('created_at')
                    .first()
                )

                if event is None:
                    break

                event.status = 'PROCESSING'
                event.attempts += 1
                event.save(
                    update_fields=['status', 'attempts', 'updated_at']
                )

                event_id = str(event.event_id)
                event_type = event.event_type
                event_payload = event.payload
                conversation_id = event.conversation_id

                resume_url = ''
                if event.conversation_link_id:
                    resume_url = event.conversation_link.n8n_resume_url

            # Route each event to its correct n8n endpoint.
            headers = {
                'Content-Type': 'application/json',
            }

            if event_type == 'CHAT_START':
                target_url = settings.N8N_CHAT_WEBHOOK_URL
                webhook_secret = settings.N8N_WEBHOOK_SECRET

                if webhook_secret:
                    headers['X-Webhook-Secret'] = webhook_secret

                if not target_url or not webhook_secret:
                    target_url = ''

            elif event_type == 'PURCHASE_DECISION':
                target_url = resume_url
                webhook_secret = settings.N8N_WEBHOOK_SECRET

                if webhook_secret:
                    headers['X-Webhook-Secret'] = webhook_secret

                if not target_url or not webhook_secret:
                    target_url = ''

            else:
                target_url = ''

            body = {
                'event_id': event_id,
                'event_type': event_type,
                'conversation_id': conversation_id,
                'payload': event_payload,
            }

            try:
                if not target_url:
                    raise requests.RequestException(
                        f'Missing destination URL or required configuration '
                        f'for event type {event_type}.'
                    )

                response = requests.post(
                    target_url,
                    json=body,
                    headers=headers,
                    timeout=REQUEST_TIMEOUT,
                )
                response.raise_for_status()

                OutboxEvent.objects.filter(event_id=event_id).update(
                    status='DELIVERED',
                    delivered_at=timezone.now(),
                    last_error='',
                )

                delivered += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Delivered event {event_id}')
                )

            except requests.RequestException as exc:
                error = str(exc)[:2000]

                current = OutboxEvent.objects.get(event_id=event_id)

                if current.attempts >= MAX_ATTEMPTS:
                    current.status = 'FAILED'
                    failed += 1
                else:
                    current.status = 'PENDING'
                    delay = min(2 ** current.attempts, 300)
                    current.next_attempt_at = (
                        timezone.now() + timedelta(seconds=delay)
                    )

                current.last_error = error
                current.save(update_fields=[
                    'status',
                    'next_attempt_at',
                    'last_error',
                    'updated_at',
                ])

                self.stderr.write(
                    self.style.ERROR(
                        f'Event {event_id} failed: {error}'
                    )
                )

        self.stdout.write(
            f'Finished. Delivered: {delivered}; '
            f'permanently failed: {failed}.'
        )
