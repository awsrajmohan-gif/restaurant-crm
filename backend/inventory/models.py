from django.conf import settings
from django.db import models


class InventoryItem(models.Model):
    name = models.CharField(max_length=100, unique=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit = models.CharField(max_length=20, default='kg')
    minimum_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )
    reorder_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} - {self.quantity} {self.unit}"


class PurchaseRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING_APPROVAL', 'Pending Approval'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('ORDER_CREATED', 'Order Created'),
    ]

    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.PROTECT,
        related_name='purchase_requests'
    )
    requested_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default='PENDING_APPROVAL'
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='purchase_requests'
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_purchase_requests'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_token_hash = models.CharField(
        max_length=64,
        blank=True
    )
    approval_token_expires_at = models.DateTimeField(
        null=True,
        blank=True
    )
    approval_token_used_at = models.DateTimeField(
        null=True,
        blank=True
    )
    idempotency_key = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['inventory_item'],
                condition=models.Q(status='PENDING_APPROVAL'),
                name='unique_pending_purchase_per_item'
            )
        ]

    def __str__(self):
        return f"Request #{self.id} - {self.inventory_item.name}"


class PurchaseRequestIdempotency(models.Model):
    idempotency_key = models.CharField(max_length=100, unique=True)
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.PROTECT,
        related_name='idempotency_records'
    )
    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.PROTECT
    )
    requested_for_id = models.PositiveBigIntegerField()
    requested_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.idempotency_key


class PurchaseOrder(models.Model):
    purchase_request = models.OneToOneField(
        PurchaseRequest,
        on_delete=models.PROTECT,
        related_name='purchase_order'
    )
    po_number = models.CharField(max_length=30, unique=True)
    supplier_name = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.po_number
