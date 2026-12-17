import logging
from decimal import Decimal, InvalidOperation
from datetime import timedelta
from io import StringIO
import hashlib
import hmac
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from oauth2_provider.contrib.rest_framework import OAuth2Authentication

from accounts.oauth_permissions import (
    CanCreatePurchase,
    CanReadInventory,
    CanPostChat,
    CanDispatchOutbox,
)
from inventory.models import InventoryItem, PurchaseRequest, PurchaseRequestIdempotency
from inventory.serializers import InventoryItemSerializer
from chat.models import ChatConversation, ChatMessage, PurchaseRequestConversation

logger = logging.getLogger(__name__)

User = get_user_model()


class ServiceInventoryListView(generics.ListAPIView):
    """
    Inventory read endpoint for the n8n machine-to-machine integration.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanReadInventory]
    serializer_class = InventoryItemSerializer

    def get_queryset(self):
        queryset = InventoryItem.objects.all().order_by('name')
        search = self.request.query_params.get('search', '').strip()

        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


class ServicePurchaseRequestCreateView(APIView):
    """
    Create or reuse a pending purchase request through the n8n integration.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanCreatePurchase]

    def post(self, request):
        inventory_item_id = request.data.get('inventory_item')
        requested_for = request.data.get('requested_for')
        requested_quantity = request.data.get('requested_quantity')
        idempotency_key = request.headers.get('Idempotency-Key', '').strip()

        if not idempotency_key:
            raise ValidationError({'Idempotency-Key': 'This header is required.'})

        if len(idempotency_key) > 100:
            raise ValidationError({'Idempotency-Key': 'Must not exceed 100 characters.'})

        try:
            inventory_item_id = int(inventory_item_id)
            requested_for = int(requested_for)
        except (TypeError, ValueError):
            raise ValidationError({
                'detail': 'inventory_item and requested_for must be valid IDs.'
            })

        try:
            requested_quantity = Decimal(str(requested_quantity))
        except (InvalidOperation, TypeError, ValueError):
            raise ValidationError({'requested_quantity': 'Enter a valid quantity.'})

        if not requested_quantity.is_finite() or requested_quantity <= 0:
            raise ValidationError({
                'requested_quantity': 'Quantity must be greater than zero.'
            })

        if requested_quantity.as_tuple().exponent < -2:
            raise ValidationError({
                'requested_quantity': 'Maximum two decimal places are allowed.'
            })

        if requested_quantity > Decimal('99999999.99'):
            raise ValidationError({
                'requested_quantity': 'Quantity exceeds the allowed maximum.'
            })

        employee = User.objects.filter(id=requested_for, is_active=True).first()
        if employee is None:
            raise ValidationError({'requested_for': 'Active employee not found.'})

        if not InventoryItem.objects.filter(id=inventory_item_id).exists():
            raise ValidationError({'inventory_item': 'Inventory item not found.'})

        def validate_replay(record):
            if (
                record.inventory_item_id != inventory_item_id
                or record.requested_for_id != employee.id
                or record.requested_quantity != requested_quantity
            ):
                raise ValidationError({
                    'detail': 'Idempotency-Key was already used with different request data.'
                })

        try:
            with transaction.atomic():
                # Serialize requests for the same inventory item.
                inventory_item = InventoryItem.objects.select_for_update().get(
                    id=inventory_item_id
                )

                # Check the new idempotency mapping first.
                replay = PurchaseRequestIdempotency.objects.select_related(
                    'purchase_request'
                ).filter(idempotency_key=idempotency_key).first()

                if replay:
                    validate_replay(replay)
                    return self.purchase_response(
                        replay.purchase_request, status.HTTP_200_OK, created=False
                    )

                # Preserve compatibility with requests created before this change.
                legacy = PurchaseRequest.objects.filter(
                    idempotency_key=idempotency_key
                ).first()

                if legacy:
                    if (
                        legacy.inventory_item_id != inventory_item.id
                        or legacy.requested_by_id != employee.id
                        or legacy.requested_quantity != requested_quantity
                    ):
                        raise ValidationError({
                            'detail': 'Idempotency-Key was already used with different request data.'
                        })

                    return self.purchase_response(
                        legacy, status.HTTP_200_OK, created=False
                    )

                # Reuse the existing pending request for this inventory item.
                purchase_request = PurchaseRequest.objects.filter(
                    inventory_item=inventory_item,
                    status='PENDING_APPROVAL'
                ).order_by('created_at', 'id').first()

                created = False

                if purchase_request is None:
                    purchase_request = PurchaseRequest.objects.create(
                        inventory_item=inventory_item,
                        requested_quantity=requested_quantity,
                        requested_by=employee,
                    )
                    created = True

                PurchaseRequestIdempotency.objects.create(
                    idempotency_key=idempotency_key,
                    purchase_request=purchase_request,
                    inventory_item=inventory_item,
                    requested_for_id=employee.id,
                    requested_quantity=requested_quantity,
                )

            return self.purchase_response(
                purchase_request,
                status.HTTP_201_CREATED if created else status.HTTP_200_OK,
                created=created
            )

        except IntegrityError:
            # Another request may have won the idempotency-key race.
            replay = PurchaseRequestIdempotency.objects.select_related(
                'purchase_request'
            ).filter(idempotency_key=idempotency_key).first()

            if replay:
                validate_replay(replay)
                return self.purchase_response(
                    replay.purchase_request, status.HTTP_200_OK, created=False
                )

            raise APIException(
                'Unable to create or reuse the purchase request. Please retry.'
            )

    @staticmethod
    def purchase_response(purchase_request, response_status, created=False):
        return Response({
            'purchase_request_id': purchase_request.id,
            'inventory_item': purchase_request.inventory_item.name,
            'requested_quantity': str(purchase_request.requested_quantity),
            'unit': purchase_request.inventory_item.unit,
            'status': purchase_request.status,
            'requested_by': purchase_request.requested_by_id,
            'created': created,
        }, status=response_status)


class ServicePurchaseApprovalLinkView(APIView):
    """
    Generate or reuse a secure manager approval token.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanCreatePurchase]

    def post(self, request, purchase_request_id):
        purchase_request = get_object_or_404(
            PurchaseRequest,
            id=purchase_request_id
        )

        if purchase_request.status != 'PENDING_APPROVAL':
            return Response(
                {
                    'error': 'Only pending purchase requests can be sent for approval.',
                    'status': purchase_request.status,
                },
                status=status.HTTP_409_CONFLICT
            )

        now = timezone.now()
        expiry = purchase_request.approval_token_expires_at

        if (
            purchase_request.approval_token_hash
            and expiry
            and expiry > now
            and purchase_request.approval_token_used_at is None
        ):
            # Reconstruct the same token for safe retries.
            expiry_value = str(int(expiry.timestamp()))
        else:
            expiry = now + timedelta(hours=24)
            expiry_value = str(int(expiry.timestamp()))

        token_payload = (
            f'purchase-approval:{purchase_request.id}:{expiry_value}'
        )

        token = hmac.new(
            settings.SECRET_KEY.encode(),
            token_payload.encode(),
            hashlib.sha256
        ).hexdigest()

        token_hash = hashlib.sha256(token.encode()).hexdigest()

        if (
            purchase_request.approval_token_hash != token_hash
            or purchase_request.approval_token_expires_at != expiry
            or purchase_request.approval_token_used_at is not None
        ):
            purchase_request.approval_token_hash = token_hash
            purchase_request.approval_token_expires_at = expiry
            purchase_request.approval_token_used_at = None

            purchase_request.save(update_fields=[
                'approval_token_hash',
                'approval_token_expires_at',
                'approval_token_used_at',
            ])

        return Response({
            'purchase_request_id': purchase_request.id,
            'approval_token': token,
            'expires_at': expiry,
            'status': purchase_request.status,
        })


class ServicePurchaseConversationLinkView(APIView):
    """
    Associate a pending purchase request with an employee conversation
    and store that conversation's n8n Wait resume URL.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanCreatePurchase]

    def post(self, request, purchase_request_id):
        conversation_id = request.data.get('conversation_id')
        employee_id = request.data.get('employee_id')
        resume_url = request.data.get('n8n_resume_url')

        if not all([conversation_id, employee_id, resume_url]):
            raise ValidationError({
                'detail': 'conversation_id, employee_id and n8n_resume_url are required.'
            })

        try:
            conversation_id = int(conversation_id)
            employee_id = int(employee_id)
        except (TypeError, ValueError):
            raise ValidationError({
                'detail': 'conversation_id and employee_id must be valid IDs.'
            })

        if not isinstance(resume_url, str):
            raise ValidationError({
                'n8n_resume_url': 'A valid URL is required.'
            })

        allowed_host = getattr(settings, 'N8N_ALLOWED_RESUME_HOST', '')
        parsed_url = urlparse(resume_url)

        if (
            not allowed_host
            or parsed_url.scheme != 'https'
            or parsed_url.hostname != allowed_host
            or parsed_url.port not in (None, 443)
            or parsed_url.username
            or parsed_url.password
            or parsed_url.fragment
        ):
            raise ValidationError({
                'n8n_resume_url': 'URL must use HTTPS on the configured n8n host.'
            })

        purchase_request = get_object_or_404(
            PurchaseRequest,
            id=purchase_request_id
        )

        if purchase_request.status != 'PENDING_APPROVAL':
            return Response(
                {'error': 'Purchase request is no longer pending.'},
                status=status.HTTP_409_CONFLICT
            )

        conversation = get_object_or_404(
            ChatConversation,
            id=conversation_id,
            employee_id=employee_id
        )

        with transaction.atomic():
            link, created = PurchaseRequestConversation.objects.get_or_create(
                purchase_request=purchase_request,
                conversation=conversation,
                defaults={'n8n_resume_url': resume_url}
            )

            if not created:
                if (
                    link.n8n_resume_url
                    and link.n8n_resume_url != resume_url
                ):
                    return Response(
                        {'error': 'A different n8n resume URL is already registered for this conversation.'},
                        status=status.HTTP_409_CONFLICT
                    )

                if not link.n8n_resume_url:
                    link.n8n_resume_url = resume_url
                    link.save(update_fields=['n8n_resume_url'])

        return Response({
            'purchase_request_id': purchase_request.id,
            'conversation_id': conversation.id,
            'link_id': link.id,
            'created': created,
            'status': purchase_request.status,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class ServiceChatMessageCreateView(APIView):
    """
    Store assistant messages sent by the n8n integration.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanPostChat]

    def post(self, request):
        conversation_id = request.data.get('conversation_id')
        content = request.data.get('content')
        client_message_id = request.data.get('client_message_id')
        purchase_request_id = request.data.get('purchase_request_id')

        try:
            conversation_id = int(conversation_id)
        except (TypeError, ValueError):
            raise ValidationError({
                'conversation_id': 'A valid conversation ID is required.'
            })

        if not isinstance(content, str) or not content.strip():
            raise ValidationError({
                'content': 'Message content is required.'
            })

        if not isinstance(client_message_id, str) or not client_message_id.strip():
            raise ValidationError({
                'client_message_id': 'A message ID is required.'
            })

        content = content.strip()
        client_message_id = client_message_id.strip()

        if len(client_message_id) > 100:
            raise ValidationError({
                'client_message_id': 'Maximum 100 characters allowed.'
            })

        conversation = get_object_or_404(
            ChatConversation,
            id=conversation_id
        )

        purchase_request = None

        if purchase_request_id is not None:
            try:
                purchase_request_id = int(purchase_request_id)
            except (TypeError, ValueError):
                raise ValidationError({
                    'purchase_request_id': 'Invalid purchase request ID.'
                })

            link_exists = PurchaseRequestConversation.objects.filter(
                purchase_request_id=purchase_request_id,
                conversation=conversation
            ).exists()

            if not link_exists:
                raise ValidationError({
                    'purchase_request_id':
                        'This purchase request is not linked to this conversation.'
                })

            purchase_request = get_object_or_404(
                PurchaseRequest,
                id=purchase_request_id
            )

        with transaction.atomic():
            message, created = ChatMessage.objects.get_or_create(
                conversation=conversation,
                client_message_id=client_message_id,
                defaults={
                    'role': 'ASSISTANT',
                    'content': content,
                    'purchase_request': purchase_request,
                }
            )

            if not created and (
                message.role != 'ASSISTANT'
                or message.content != content
                or message.purchase_request_id != (
                    purchase_request.id if purchase_request else None
                )
            ):
                return Response(
                    {'error': 'Message ID was already used with different data.'},
                    status=status.HTTP_409_CONFLICT
                )

            conversation.save(update_fields=['updated_at'])

        return Response({
            'message_id': message.id,
            'conversation_id': conversation.id,
            'client_message_id': message.client_message_id,
            'created': created,
        }, status=(
            status.HTTP_201_CREATED
            if created
            else status.HTTP_200_OK
        ))


class ServiceOutboxDispatchView(APIView):
    """
    Secure endpoint for n8n to trigger pending outbox delivery.
    """
    authentication_classes = [OAuth2Authentication]
    permission_classes = [CanDispatchOutbox]

    def post(self, request):
        try:
            output = StringIO()
            call_command(
                'dispatch_outbox',
                limit=20,
                stdout=output,
                stderr=output,
            )

            return Response({
                'success': True,
                'message': 'Outbox dispatch completed.',
                'output': output.getvalue(),
            })

        except Exception:
            logger.exception('Outbox dispatch endpoint failed')
            return Response(
                {'success': False, 'message': 'Outbox dispatch failed.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
