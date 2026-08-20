from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from apps.common.models import TimeStampedModel

from .constants import (
    DeliveryStatus,
    NotificationChannel,
    NotificationEventType,
)


class NotificationTemplate(TimeStampedModel):
    """Configurable multi-channel message template for business events."""

    event_type = models.CharField(
        max_length=50,
        choices=NotificationEventType.CHOICES,
        db_index=True,
    )
    channel = models.CharField(
        max_length=30,
        choices=NotificationChannel.CHOICES,
        db_index=True,
    )
    title_template = models.CharField(
        max_length=255,
        blank=True,
        help_text="Subject or header template with optional {{ placeholders }}.",
    )
    body_template = models.TextField(
        help_text="Message body template supporting variable placeholders.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Controls if notifications are generated for this channel and event.",
    )
    whatsapp_template_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Official Meta pre-approved WhatsApp template name (e.g. 'order_confirmation_v1').",
    )
    whatsapp_template_language = models.CharField(
        max_length=10,
        default="en_US",
        help_text="Template language code.",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata or channel specific configurations.",
    )

    class Meta:
        verbose_name = "Notification Template"
        verbose_name_plural = "Notification Templates"
        unique_together = ("event_type", "channel")
        ordering = ["event_type", "channel"]

    def __str__(self) -> str:
        return f"Template [{self.channel}] for {self.event_type} ({'Active' if self.is_active else 'Disabled'})"


class Notification(TimeStampedModel):
    """Rendered notification message destined for a user across a specific channel."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="notifications",
    )
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=30, blank=True)
    event_type = models.CharField(
        max_length=50,
        choices=NotificationEventType.CHOICES,
        db_index=True,
    )
    channel = models.CharField(
        max_length=30,
        choices=NotificationChannel.CHOICES,
        db_index=True,
    )
    subject = models.CharField(max_length=255, blank=True)
    message = models.TextField()
    context_data = models.JSONField(
        default=dict,
        blank=True,
        encoder=DjangoJSONEncoder,
        help_text="Structured context used when rendering this notification.",
    )
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text="Prevents duplicate notification creation from identical event triggers.",
    )
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Notification {self.event_type} [{self.channel}] -> {self.recipient_email or self.recipient_phone or 'User'}"


class NotificationDelivery(TimeStampedModel):
    """Delivery dispatch attempt record and audit log for a notification."""

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    provider = models.CharField(
        max_length=50,
        db_index=True,
        help_text="Identifier of provider used (e.g. WHATSAPP_CLOUD_API, EMAIL_DJANGO).",
    )
    status = models.CharField(
        max_length=30,
        choices=DeliveryStatus.CHOICES,
        default=DeliveryStatus.PENDING,
        db_index=True,
    )
    provider_message_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="External message ID returned by provider (e.g. WhatsApp wamid).",
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)
    error_message = models.TextField(blank=True)
    response_payload = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)

    class Meta:
        verbose_name = "Notification Delivery"
        verbose_name_plural = "Notification Deliveries"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Delivery [{self.provider}] - {self.status} (Retries: {self.retry_count}/{self.max_retries})"
