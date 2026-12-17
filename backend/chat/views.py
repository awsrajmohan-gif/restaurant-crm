from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ChatConversation, ChatMessage, OutboxEvent
from .serializers import ChatConversationSerializer, ChatMessageSerializer


class ChatConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ChatConversation.objects.filter(
            employee=self.request.user
        ).prefetch_related('messages')

    def perform_create(self, serializer):
        serializer.save(employee=self.request.user)


class ChatMessageListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_conversation(self, conversation_id):
        return get_object_or_404(
            ChatConversation,
            id=conversation_id,
            employee=self.request.user
        )

    def get(self, request, conversation_id):
        conversation = self.get_conversation(conversation_id)

        messages = conversation.messages.select_related(
            'purchase_request'
        ).order_by('created_at', 'id')

        serializer = ChatMessageSerializer(messages, many=True)
        return Response(serializer.data)

    def post(self, request, conversation_id):
        conversation = self.get_conversation(conversation_id)

        content = request.data.get('content')
        client_message_id = request.data.get('client_message_id')

        if not isinstance(content, str) or not content.strip():
            return Response(
                {'error': 'Message content is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(client_message_id, str) or not client_message_id.strip():
            return Response(
                {'error': 'client_message_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(client_message_id) > 100:
            return Response(
                {'error': 'client_message_id cannot exceed 100 characters.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        client_message_id = client_message_id.strip()
        content = content.strip()

        with transaction.atomic():
            message, created = ChatMessage.objects.get_or_create(
                conversation=conversation,
                client_message_id=client_message_id,
                defaults={
                    'role': 'USER',
                    'content': content,
                }
            )

            if not created:
                if message.role != 'USER' or message.content != content:
                    return Response(
                        {'error': 'client_message_id was already used for a different message.'},
                        status=status.HTTP_409_CONFLICT
                    )

            event, event_created = OutboxEvent.objects.get_or_create(
                dedupe_key=(
                    f"chat-start:{conversation.id}:{client_message_id}"
                ),
                defaults={
                    'event_type': 'CHAT_START',
                    'conversation': conversation,
                    'payload': {
                        'message_id': message.id,
                        'client_message_id': client_message_id,
                        'conversation_id': conversation.id,
                        'employee_id': request.user.id,
                        'message': message.content,
                    }
                }
            )

            if not event_created and event.conversation_id != conversation.id:
                return Response(
                    {'error': 'Chat event conflict.'},
                    status=status.HTTP_409_CONFLICT
                )

            conversation.save(update_fields=['updated_at'])

        serializer = ChatMessageSerializer(message)

        return Response(
            {
                'message': serializer.data,
                'event_id': str(event.event_id),
                'created': created,
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            )
        )
