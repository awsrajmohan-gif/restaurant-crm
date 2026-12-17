import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class ChatConversation(models.Model):
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_conversations'
    )
    title = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Conversation #{self.id} - {self.employee}"


class ChatMessage(models.Model):
    ROLE_CHOICES = [
        ('USER', 'User'),
        ('ASSISTANT', 'Assistant'),
        ('SYSTEM', 'System'),
    ]

    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    client_message_id = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )
    purchase_request = models.ForeignKey(
        'inventory.PurchaseRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='chat_messages'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['conversation', 'client_message_id'],
                condition=Q(client_message_id__isnull=False),
                name='unique_chat_client_message'
            )
        ]

    def __str__(self):
        return f"{self.role} message - Conversation #{self.conversation_id}"


class PurchaseRequestConversation(models.Model):
    purchase_request = models.ForeignKey(
        'inventory.PurchaseRequest',
        on_delete=models.CASCADE,
        related_name='conversation_links'
    )
    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        related_name='purchase_request_links'
    )
    n8n_resume_url = models.URLField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['purchase_request', 'conversation'],
                name='unique_purchase_request_conversation'
            )
        ]

    def __str__(self):
        return (
            f"Purchase Request #{self.purchase_request_id} "
            f"- Conversation #{self.conversation_id}"
        )


class OutboxEvent(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('DELIVERED', 'Delivered'),
        ('FAILED', 'Failed'),
    ]

    EVENT_TYPE_CHOICES = [
        ('CHAT_START', 'Chat Start'),
        ('PURCHASE_DECISION', 'Purchase Decision'),
    ]

    event_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )
    event_type = models.CharField(
        max_length=50,
        choices=EVENT_TYPE_CHOICES
    )
    conversation = models.ForeignKey(
        ChatConversation,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='outbox_events'
    )
    conversation_link = models.ForeignKey(
        PurchaseRequestConversation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='outbox_events'
    )
    payload = models.JSONField(default=dict)
    dedupe_key = models.CharField(max_length=200, unique=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    last_error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(
                fields=['status', 'next_attempt_at'],
                name='outbox_status_retry_idx'
            )
        ]

    def __str__(self):
        return f"{self.event_type} - {self.status} - Event #{self.id}"
