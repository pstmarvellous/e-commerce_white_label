from rest_framework import serializers

from .constants import (
    NotificationChannel,
    NotificationEventType,
)
from .models import Notification, NotificationDelivery, NotificationTemplate


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = (
            "id",
            "event_type",
            "channel",
            "title_template",
            "body_template",
            "is_active",
            "whatsapp_template_name",
            "whatsapp_template_language",
            "metadata",
            "created_at",
            "updated_at",
        )


class NotificationDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationDelivery
        fields = (
            "id",
            "provider",
            "status",
            "provider_message_id",
            "sent_at",
            "delivered_at",
            "retry_count",
            "max_retries",
            "error_message",
            "response_payload",
            "created_at",
        )


class NotificationDetailSerializer(serializers.ModelSerializer):
    recipient_email_display = serializers.CharField(source="recipient_email", read_only=True)
    deliveries = NotificationDeliverySerializer(many=True, read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id",
            "recipient_id",
            "recipient_email_display",
            "recipient_phone",
            "event_type",
            "channel",
            "subject",
            "message",
            "context_data",
            "idempotency_key",
            "is_read",
            "read_at",
            "deliveries",
            "created_at",
        )


class NotificationListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = (
            "id",
            "event_type",
            "channel",
            "subject",
            "message",
            "is_read",
            "read_at",
            "created_at",
        )


class TemplateCreateOrUpdateSerializer(serializers.Serializer):
    event_type = serializers.ChoiceField(choices=NotificationEventType.CHOICES)
    channel = serializers.ChoiceField(choices=NotificationChannel.CHOICES)
    title_template = serializers.CharField(required=False, allow_blank=True, default="")
    body_template = serializers.CharField(required=True, min_length=1)
    is_active = serializers.BooleanField(required=False, default=True)
    whatsapp_template_name = serializers.CharField(required=False, allow_blank=True, default="")
    whatsapp_template_language = serializers.CharField(required=False, default="en_US")
    metadata = serializers.DictField(required=False, default=dict)


class BusinessEventPublishSerializer(serializers.Serializer):
    event_type = serializers.ChoiceField(choices=NotificationEventType.CHOICES)
    context_data = serializers.DictField(required=True)
    recipient_email = serializers.EmailField(required=False, allow_blank=True, default="")
    recipient_phone = serializers.CharField(required=False, allow_blank=True, default="")
    channels = serializers.ListField(
        child=serializers.ChoiceField(choices=NotificationChannel.CHOICES),
        required=False,
        default=list,
    )
    idempotency_key = serializers.CharField(required=False, allow_blank=True, default="")
