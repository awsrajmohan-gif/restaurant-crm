from rest_framework import serializers

from .models import ChatConversation, ChatMessage


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = [
            'id',
            'conversation',
            'role',
            'content',
            'client_message_id',
            'purchase_request',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'conversation',
            'role',
            'purchase_request',
            'created_at',
        ]


class ChatConversationSerializer(serializers.ModelSerializer):
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatConversation
        fields = [
            'id',
            'title',
            'created_at',
            'updated_at',
            'last_message',
        ]

    def get_last_message(self, obj):
        message = obj.messages.order_by('-created_at').first()

        if not message:
            return None

        return {
            'id': message.id,
            'role': message.role,
            'content': message.content,
            'created_at': message.created_at,
        }
