from rest_framework import serializers

from .constants import TicketPriority, TicketStatus
from .models import ChatMessage, ChatSession, SupportTicket


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = (
            "id",
            "role",
            "content",
            "name",
            "tool_calls",
            "created_at",
        )


class ChatSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatSession
        fields = (
            "id",
            "session_key",
            "customer_email",
            "status",
            "created_at",
            "updated_at",
        )


class ChatSessionCreateSerializer(serializers.Serializer):
    session_key = serializers.CharField(required=False, allow_blank=True, default="")
    customer_email = serializers.EmailField(required=False, allow_blank=True, default="")


class ChatSendMessageSerializer(serializers.Serializer):
    content = serializers.CharField(required=True, min_length=1)


class ChatEscalateSerializer(serializers.Serializer):
    subject = serializers.CharField(required=True, min_length=3)
    description = serializers.CharField(required=True, min_length=5)
    priority = serializers.ChoiceField(
        choices=TicketPriority.CHOICES, default=TicketPriority.MEDIUM
    )


class SupportTicketSerializer(serializers.ModelSerializer):
    customer_email_display = serializers.CharField(source="customer_email", read_only=True)
    assigned_to_email = serializers.EmailField(
        source="assigned_to.email", read_only=True, default=None
    )

    class Meta:
        model = SupportTicket
        fields = (
            "id",
            "ticket_number",
            "session_id",
            "customer_id",
            "customer_email_display",
            "customer_name",
            "subject",
            "description",
            "priority",
            "status",
            "assigned_to_email",
            "resolution_notes",
            "resolved_at",
            "created_at",
            "updated_at",
        )


class SupportTicketUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=TicketStatus.CHOICES, required=False)
    priority = serializers.ChoiceField(choices=TicketPriority.CHOICES, required=False)
    assigned_to_id = serializers.UUIDField(required=False, allow_null=True)
    resolution_notes = serializers.CharField(required=False, allow_blank=True)
