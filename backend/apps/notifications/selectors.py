from typing import Any

from django.db.models import Prefetch, Q, QuerySet

from .exceptions import NotificationNotFoundError, TemplateNotFoundError
from .models import Notification, NotificationDelivery, NotificationTemplate


def _notification_base_queryset() -> QuerySet[Notification]:
    deliveries_prefetch = Prefetch(
        "deliveries",
        queryset=NotificationDelivery.objects.order_by("-created_at"),
    )
    return Notification.objects.select_related("recipient").prefetch_related(deliveries_prefetch)


def get_notification_by_id(
    notification_id: str,
    user: Any | None = None,
) -> Notification:
    """Retrieve notification by UUID with optional recipient ownership validation."""
    qs = _notification_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(recipient=user)

    try:
        return qs.get(id=notification_id)
    except (Notification.DoesNotExist, ValueError) as err:
        raise NotificationNotFoundError(f"Notification '{notification_id}' not found.") from err


def list_user_notifications(
    user: Any,
    unread_only: bool = False,
) -> QuerySet[Notification]:
    """Retrieve all in-app notifications for the authenticated user."""
    qs = _notification_base_queryset().filter(recipient=user, channel="IN_APP").order_by("-created_at")
    if unread_only:
        qs = qs.filter(is_read=False)
    return qs


def get_user_unread_notification_count(user: Any) -> int:
    """Count unread in-app notifications for user."""
    return Notification.objects.filter(recipient=user, channel="IN_APP", is_read=False).count()


def list_admin_notifications(
    channel: str | None = None,
    event_type: str | None = None,
    search: str | None = None,
) -> QuerySet[Notification]:
    """List notifications across all channels for administrator inspection."""
    qs = _notification_base_queryset().order_by("-created_at")

    if channel:
        qs = qs.filter(channel=channel)

    if event_type:
        qs = qs.filter(event_type=event_type)

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(recipient_email__icontains=query)
            | Q(recipient_phone__icontains=query)
            | Q(subject__icontains=query)
            | Q(message__icontains=query)
        )

    return qs


def list_notification_templates(
    event_type: str | None = None,
    channel: str | None = None,
) -> QuerySet[NotificationTemplate]:
    """List notification templates with optional event and channel filters."""
    qs = NotificationTemplate.objects.all().order_by("event_type", "channel")
    if event_type:
        qs = qs.filter(event_type=event_type)
    if channel:
        qs = qs.filter(channel=channel)
    return qs


def get_template_for_event(
    event_type: str,
    channel: str,
) -> NotificationTemplate | None:
    """Retrieve active template for an event and channel pair."""
    return (
        NotificationTemplate.objects.filter(
            event_type=event_type,
            channel=channel,
            is_active=True,
        )
        .first()
    )


def get_template_by_id(template_id: str) -> NotificationTemplate:
    """Retrieve template by UUID."""
    try:
        return NotificationTemplate.objects.get(id=template_id)
    except (NotificationTemplate.DoesNotExist, ValueError) as err:
        raise TemplateNotFoundError(f"Notification template '{template_id}' not found.") from err
