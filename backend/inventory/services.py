import hashlib
import hmac

from django.db import transaction
from django.utils import timezone

from .models import PurchaseRequest, PurchaseOrder, InventoryItem
from chat.models import OutboxEvent


def queue_purchase_decision_events(purchase_request, decision_result):
    """
    Create one durable outbox event for every linked conversation.
    Must be called inside the purchase approval transaction.
    """
    conversation_links = purchase_request.conversation_links.select_related(
        'conversation'
    )

    for link in conversation_links:
        OutboxEvent.objects.get_or_create(
            dedupe_key=(
                f"purchase-decision:"
                f"{purchase_request.id}:"
                f"{link.conversation_id}"
            ),
            defaults={
                'event_type': 'PURCHASE_DECISION',
                'conversation_link': link,
                'conversation': link.conversation,
                'payload': decision_result,
            }
        )


@transaction.atomic
def process_purchase_approval(
    purchase_request_id,
    token=None,
    decision=None,
    approved_by=None
):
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

    if decision not in ['approve', 'reject']:
        return {
            'success': False,
            'message': 'Invalid decision. Use approve or reject.'
        }

    # Legacy token validation remains active when no manager is supplied.
    if approved_by is None:
        if not isinstance(token, str) or not token:
            return {
                'success': False,
                'message': 'A valid approval token is required.'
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

    now = timezone.now()

    purchase_request.approval_token_used_at = now
    purchase_request.approved_by = approved_by

    inventory_item = (
        InventoryItem.objects
        .select_for_update()
        .get(id=purchase_request.inventory_item_id)
    )

    if decision == 'reject':
        purchase_request.status = 'REJECTED'

        purchase_request.save(update_fields=[
            'status',
            'approved_by',
            'approval_token_used_at'
        ])

        result = {
            'success': True,
            'message': 'Purchase request rejected by manager.',
            'purchase_request_id': purchase_request.id,
            'decision': 'rejected',
            'status': purchase_request.status,
            'inventory_item': inventory_item.name,
            'inventory_quantity': str(inventory_item.quantity),
            'inventory_unit': inventory_item.unit,
            'decided_at': now.isoformat(),
            'approved_by': approved_by.id if approved_by else None,
        }

        queue_purchase_decision_events(purchase_request, result)
        return result

    po_number = f"PO-{purchase_request.id:06d}"

    purchase_order, created = PurchaseOrder.objects.get_or_create(
        purchase_request=purchase_request,
        defaults={
            'po_number': po_number,
            'supplier_name': ''
        }
    )

    if created:
        inventory_item.quantity += purchase_request.requested_quantity
        inventory_item.save(update_fields=[
            'quantity',
            'updated_at'
        ])

    purchase_request.status = 'ORDER_CREATED'
    purchase_request.approved_at = now

    purchase_request.save(update_fields=[
        'status',
        'approved_at',
        'approved_by',
        'approval_token_used_at'
    ])

    result = {
        'success': True,
        'message': 'Purchase request approved and purchase order created.',
        'purchase_request_id': purchase_request.id,
        'decision': 'approved',
        'purchase_order_id': purchase_order.id,
        'po_number': purchase_order.po_number,
        'status': purchase_request.status,
        'inventory_item': inventory_item.name,
        'added_quantity': str(purchase_request.requested_quantity),
        'inventory_quantity': str(inventory_item.quantity),
        'inventory_unit': inventory_item.unit,
        'decided_at': now.isoformat(),
        'approved_by': approved_by.id if approved_by else None,
    }

    queue_purchase_decision_events(purchase_request, result)
    return result
