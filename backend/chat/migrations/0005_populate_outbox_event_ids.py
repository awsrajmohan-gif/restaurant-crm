import uuid

from django.db import migrations


def populate_event_ids(apps, schema_editor):
    OutboxEvent = apps.get_model('chat', 'OutboxEvent')

    for event in OutboxEvent.objects.filter(event_id__isnull=True).iterator():
        event.event_id = uuid.uuid4()
        event.save(update_fields=['event_id'])


class Migration(migrations.Migration):

    dependencies = [
        ('chat', '0004_outboxevent_conversation_outboxevent_event_id'),
    ]

    operations = [
        migrations.RunPython(
            populate_event_ids,
            migrations.RunPython.noop
        ),
    ]
