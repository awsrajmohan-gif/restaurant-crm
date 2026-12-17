from django.urls import path

from .service_views import (
    ServiceChatMessageCreateView,
    ServiceInventoryListView,
    ServicePurchaseRequestCreateView,
    ServicePurchaseApprovalLinkView,
    ServicePurchaseConversationLinkView,
    ServiceOutboxDispatchView,
)

urlpatterns = [
    path('chat/messages/', ServiceChatMessageCreateView.as_view(), name='service-chat-message-create'),
    path('inventory/', ServiceInventoryListView.as_view(), name='service-inventory-list'),
    path('purchase-requests/', ServicePurchaseRequestCreateView.as_view(), name='service-purchase-request-create'),
    path(
        'purchase-requests/<int:purchase_request_id>/approval-link/',
        ServicePurchaseApprovalLinkView.as_view(),
        name='service-purchase-approval-link'
    ),
    path(
        'purchase-requests/<int:purchase_request_id>/chat-link/',
        ServicePurchaseConversationLinkView.as_view(),
        name='service-purchase-conversation-link'
    ),
    path(
        'outbox/dispatch/',
        ServiceOutboxDispatchView.as_view(),
        name='service-outbox-dispatch'
    ),
]
