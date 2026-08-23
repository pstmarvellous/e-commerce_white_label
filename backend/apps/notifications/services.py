import re
import uuid
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from .constants import (
    DeliveryStatus,
    NotificationChannel,
    NotificationEventType,
)
from .exceptions import (
    NotificationDeliveryError,
    NotificationNotFoundError,
)
from .models import Notification, NotificationDelivery, NotificationTemplate
from .providers.factory import get_notification_provider

_DEFAULT_FALLBACK_TEMPLATES = {
    NotificationEventType.ORDER_CREATED: {
        "title": "Order Confirmation - {{ order_number }}",
        "body": "Hi {{ customer_name }}, your order {{ order_number }} for ${{ total_amount }} has been received and is being processed.",
    },
    NotificationEventType.PAYMENT_CONFIRMED: {
        "title": "Payment Confirmed - {{ order_number }}",
        "body": "Hi {{ customer_name }}, payment for order {{ order_number }} was successful. We are preparing your shipment!",
    },
    NotificationEventType.ORDER_SHIPPED: {
        "title": "Your Order Has Shipped! - {{ order_number }}",
        "body": "Great news {{ customer_name }}! Order {{ order_number }} has shipped via {{ carrier }} with tracking number {{ tracking_number }}.",
    },
    NotificationEventType.OUT_FOR_DELIVERY: {
        "title": "Out for Delivery - {{ order_number }}",
        "body": "Your order {{ order_number }} is out for delivery today with tracking number {{ tracking_number }}.",
    },
    NotificationEventType.ORDER_DELIVERED: {
        "title": "Order Delivered - {{ order_number }}",
        "body": "Package for order {{ order_number }} was delivered. Thank you for shopping with us!",
    },
    NotificationEventType.REFUND_REQUESTED: {
        "title": "Refund Request Received - {{ order_number }}",
        "body": "Your refund request for ${{ requested_amount }} on order {{ order_number }} has been submitted and is under review.",
    },
    NotificationEventType.REFUND_APPROVED: {
        "title": "Refund Approved - {{ order_number }}",
        "body": "Your refund for ${{ approved_amount }} on order {{ order_number }} has been approved and disbursed.",
    },
    NotificationEventType.REFUND_COMPLETED: {
        "title": "Refund Completed - {{ order_number }}",
        "body": "Your refund on order {{ order_number }} has been fully processed.",
    },
}


def render_template_string(template_str: str, context_data: dict[str, Any]) -> str:
    """
    Interpolate context variables matching `{{ variable_name }}` syntax.
    """
    if not template_str:
        return ""

    def _replacer(match: re.Match) -> str:
        var_name = match.group(1).strip()
        val = context_data.get(var_name, "")
        if isinstance(val, Decimal):
            return f"{val:.2f}"
        return str(val)

    return re.sub(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}", _replacer, template_str)


@transaction.atomic
def publish_business_event(
    *,
    event_type: str,
    context_data: dict[str, Any],
    recipient: Any | None = None,
    recipient_email: str = "",
    recipient_phone: str = "",
    channels: list[str] | None = None,
    idempotency_key: str | None = None,
) -> list[Notification]:
    """
    Publish a domain event, render multi-channel message payloads, and trigger delivery workers.
    """
    target_channels = channels or [
        NotificationChannel.IN_APP,
        NotificationChannel.EMAIL,
        NotificationChannel.WHATSAPP,
    ]

    # Resolve active templates from database
    db_templates = NotificationTemplate.objects.filter(
        event_type=event_type,
        channel__in=target_channels,
        is_active=True,
    )
    template_map = {t.channel: t for t in db_templates}

    created_notifications: list[Notification] = []
    email = recipient_email or (recipient.email if recipient else "")
    phone = recipient_phone or getattr(recipient, "phone_number", "")

    for channel in target_channels:
        # Check if recipient channel info is available
        if channel == NotificationChannel.EMAIL and not email:
            continue
        if channel == NotificationChannel.WHATSAPP and not phone:
            continue
        if channel == NotificationChannel.IN_APP and not recipient:
            continue

        template = template_map.get(channel)
        if template:
            raw_title = template.title_template
            raw_body = template.body_template
        else:
            default_tpl = _DEFAULT_FALLBACK_TEMPLATES.get(
                event_type,
                {"title": f"Notification: {event_type}", "body": "You have a new update."},
            )
            raw_title = default_tpl["title"]
            raw_body = default_tpl["body"]

        subject = render_template_string(raw_title, context_data)
        message = render_template_string(raw_body, context_data)

        chan_idempotency = f"{idempotency_key}_{channel}" if idempotency_key else None
        if chan_idempotency:
            existing = Notification.objects.filter(idempotency_key=chan_idempotency).first()
            if existing:
                created_notifications.append(existing)
                continue

        # Sanitize context_data to JSON-serializable types
        serializable_context = {
            k: (str(v) if isinstance(v, (Decimal, uuid.UUID)) else v)
            for k, v in context_data.items()
        }

        notification = Notification.objects.create(
            recipient=recipient,
            recipient_email=email,
            recipient_phone=phone,
            event_type=event_type,
            channel=channel,
            subject=subject,
            message=message,
            context_data=serializable_context,
            idempotency_key=chan_idempotency,
        )

        provider = get_notification_provider(channel=channel)
        delivery = NotificationDelivery.objects.create(
            notification=notification,
            provider=provider.provider_name,
            status=DeliveryStatus.PENDING,
        )

        # Dispatch delivery synchronously or queue worker
        send_notification_delivery(delivery_id=str(delivery.id))
        created_notifications.append(notification)

    return created_notifications


@transaction.atomic
def send_notification_delivery(*, delivery_id: str) -> NotificationDelivery:
    """
    Execute delivery dispatch with provider and audit log attempt outcome.
    """
    try:
        delivery = (
            NotificationDelivery.objects.select_for_update()
            .select_related("notification", "notification__recipient")
            .get(id=delivery_id)
        )
    except (NotificationDelivery.DoesNotExist, ValueError) as err:
        raise NotificationDeliveryError(f"Delivery record '{delivery_id}' not found.") from err

    notification = delivery.notification
    provider = get_notification_provider(
        channel=notification.channel,
        provider_name=delivery.provider,
    )

    delivery.status = DeliveryStatus.PROCESSING
    delivery.save(update_fields=["status", "updated_at"])

    result = provider.send_notification(notification=notification, delivery=delivery)

    if result.get("is_success"):
        delivery.status = DeliveryStatus.SENT
        delivery.provider_message_id = result.get("provider_message_id", "")
        delivery.sent_at = timezone.now()
        delivery.response_payload = result.get("response_payload", {})
        delivery.error_message = ""
    else:
        delivery.retry_count += 1
        delivery.error_message = result.get("error_message", "Unknown provider dispatch error.")
        delivery.response_payload = result.get("response_payload", {})
        if delivery.retry_count >= delivery.max_retries:
            delivery.status = DeliveryStatus.FAILED
        else:
            delivery.status = DeliveryStatus.PENDING

    delivery.save(
        update_fields=[
            "status",
            "provider_message_id",
            "sent_at",
            "retry_count",
            "error_message",
            "response_payload",
            "updated_at",
        ]
    )
    return delivery


@transaction.atomic
def mark_notification_as_read(*, notification_id: str, user: Any) -> Notification:
    """Mark a user's in-app notification as read."""
    try:
        notification = Notification.objects.select_for_update().get(
            id=notification_id, recipient=user
        )
    except Notification.DoesNotExist as err:
        raise NotificationNotFoundError(f"Notification '{notification_id}' not found.") from err

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at", "updated_at"])

    return notification


@transaction.atomic
def mark_all_notifications_as_read(*, user: Any) -> int:
    """Mark all unread in-app notifications for user as read."""
    now = timezone.now()
    count = Notification.objects.filter(
        recipient=user, channel=NotificationChannel.IN_APP, is_read=False
    ).update(
        is_read=True,
        read_at=now,
        updated_at=now,
    )
    return count


@transaction.atomic
def create_or_update_template(
    *,
    event_type: str,
    channel: str,
    body_template: str,
    title_template: str = "",
    is_active: bool = True,
    whatsapp_template_name: str = "",
    whatsapp_template_language: str = "en_US",
    metadata: dict[str, Any] | None = None,
) -> NotificationTemplate:
    """Create or update database notification template."""
    template, created = NotificationTemplate.objects.update_or_create(
        event_type=event_type,
        channel=channel,
        defaults={
            "title_template": title_template,
            "body_template": body_template,
            "is_active": is_active,
            "whatsapp_template_name": whatsapp_template_name,
            "whatsapp_template_language": whatsapp_template_language,
            "metadata": metadata or {},
        },
    )
    return template
