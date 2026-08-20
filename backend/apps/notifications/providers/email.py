import uuid
from typing import Any

from django.conf import settings
from django.core.mail import send_mail

from ..constants import NotificationProviderName
from .base import BaseNotificationProvider


class EmailNotificationProvider(BaseNotificationProvider):
    """Standard Django SMTP / Console email notification provider."""

    @property
    def provider_name(self) -> str:
        return NotificationProviderName.EMAIL_DJANGO

    def send_notification(
        self,
        notification: Any,
        delivery: Any,
    ) -> dict[str, Any]:
        email = (notification.recipient_email or "").strip()
        if not email:
            return {
                "is_success": False,
                "provider_message_id": "",
                "response_payload": {"error": "Missing recipient email."},
                "error_message": "Missing recipient email address for email delivery.",
            }

        subject = notification.subject or "Notification from CommerceForge"
        body = notification.message
        from_email = getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@commerceforge.local")

        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=from_email,
                recipient_list=[email],
                fail_silently=False,
            )
            msg_id = f"mail_{uuid.uuid4().hex[:16]}"
            return {
                "is_success": True,
                "provider_message_id": msg_id,
                "response_payload": {"status": "sent", "recipient": email},
                "error_message": "",
            }
        except Exception as exc:
            return {
                "is_success": False,
                "provider_message_id": "",
                "response_payload": {"exception": str(exc)},
                "error_message": f"Email sending failed: {exc}",
            }
