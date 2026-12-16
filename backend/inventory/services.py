import hashlib
import hmac

from django.db import transaction
from django.utils import timezone

from .models import PurchaseRequest, PurchaseOrder, InventoryItem


@transaction.atomic
def process_purchase_approval(purchase_request_id, token, decision):
    purchase_request = (
        PurchaseRequest.objects
        .select_for_update()
        .get(id=purchase_request_id)
    )

    if purchase_request.status != 'PENDING_APPROVAL':
        return {
            'success': False,
            'message': 'This purchase request is no longer pending.'
        }

    if not purchase_request.approval_token_hash:
        return {
            'success': False,
            'message': 'No valid approval token exists.'
        }

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    if not hmac.compare_digest(
        token_hash,
        purchase_request.approval_token_hash
    ):
        return {
            'success': False,
            'message': 'Invalid approval token.'
        }

    if purchase_request.approval_token_used_at is not None:
        return {
            'success': False,
            'message': 'This approval token has already been used.'
        }

    if (
        purchase_request.approval_token_expires_at is None
        or purchase_request.approval_token_expires_at <= timezone.now()
    ):
        return {
            'success': False,
            'message': 'This approval token has expired.'
        }

    if decision not in ['approve', 'reject']:
        return {
            'success': False,
            'message': 'Invalid decision. Use approve or reject.'
        }

    purchase_request.approval_token_used_at = timezone.now()

    if decision == 'reject':
        purchase_request.status = 'REJECTED'

        purchase_request.save(update_fields=[
            'status',
            'approval_token_used_at'
        ])

        return {
            'success': True,
            'message': 'Purchase request rejected by manager.',
            'purchase_request_id': purchase_request.id,
            'status': purchase_request.status,
            'inventory_quantity': str(
                purchase_request.inventory_item.quantity
            )
        }

    # Lock the inventory row to prevent concurrent stock updates.
    inventory_item = (
        InventoryItem.objects
        .select_for_update()
        .get(id=purchase_request.inventory_item_id)
    )

    # Create the purchase order.
    po_number = f"PO-{purchase_request.id:06d}"

    purchase_order, created = PurchaseOrder.objects.get_or_create(
        purchase_request=purchase_request,
        defaults={
            'po_number': po_number,
            'supplier_name': ''
        }
    )

    # Increase inventory only when the PO is first created.
    if created:
        inventory_item.quantity += purchase_request.requested_quantity
        inventory_item.save(update_fields=[
            'quantity',
            'updated_at'
        ])

    purchase_request.status = 'ORDER_CREATED'
    purchase_request.approved_at = timezone.now()

    purchase_request.save(update_fields=[
        'status',
        'approved_at',
        'approval_token_used_at'
    ])

    return {
        'success': True,
        'message': 'Purchase request approved and purchase order created.',
        'purchase_request_id': purchase_request.id,
        'purchase_order_id': purchase_order.id,
        'po_number': purchase_order.po_number,
        'status': purchase_request.status,
        'inventory_item': inventory_item.name,
        'added_quantity': str(purchase_request.requested_quantity),
        'inventory_quantity': str(inventory_item.quantity)
    }
