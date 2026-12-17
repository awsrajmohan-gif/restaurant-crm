from django.urls import path

from .views import (
    ChatConversationListCreateView,
    ChatMessageListCreateView,
)

urlpatterns = [
    path(
        'conversations/',
        ChatConversationListCreateView.as_view(),
        name='chat-conversation-list-create'
    ),
    path(
        'conversations/<int:conversation_id>/messages/',
        ChatMessageListCreateView.as_view(),
        name='chat-message-list-create'
    ),
]
