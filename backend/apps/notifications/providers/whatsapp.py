import uuid
from typing import Any

from django.conf import settings

from ..constants import NotificationProviderName
from .base import BaseNotificationProvider


class WhatsAppCloudApiProvider(BaseNotificationProvider):
    """Official Meta WhatsApp Business Cloud API message provider."""

    @property
    def provider_name(self) -> str:
        return NotificationProviderName.WHATSAPP_CLOUD_API

    def _get_api_config(self) -> dict[str, str]:
        return {
            "access_token": getattr(
                settings, "WHATSAPP_ACCESS_TOKEN", "mock_whatsapp_access_token"
            ),
            "phone_number_id": getattr(
                settings, "WHATSAPP_PHONE_NUMBER_ID", "mock_phone_number_id"
            ),
            "api_version": getattr(settings, "WHATSAPP_API_VERSION", "v18.0"),
        }

    def format_phone_number(self, phone: str) -> str:
        """Sanitize phone number to international E.164 digits without spaces or leading +."""
        return (
            phone.replace("+", "")
            .replace(" ", "")
            .replace("-", "")
            .replace("(", "")
            .replace(")", "")
            .strip()
        )

    def send_notification(
        self,
        notification: Any,
        delivery: Any,
    ) -> dict[str, Any]:
        phone = self.format_phone_number(notification.recipient_phone)
        if not phone:
            return {
                "is_success": False,
                "provider_message_id": "",
                "response_payload": {"error": "Missing or invalid recipient phone number."},
                "error_message": "Missing recipient phone number for WhatsApp delivery.",
            }

        # Simulated failure test trigger
        if "fail" in phone.lower() or "000000" in phone:
            return {
                "is_success": False,
                "provider_message_id": "",
                "response_payload": {
                    "error": {"message": "Invalid recipient phone number.", "code": 100}
                },
                "error_message": "Meta Cloud API rejected phone number.",
            }

        message_id = f"wamid.{uuid.uuid4().hex[:20]}"
        return {
            "is_success": True,
            "provider_message_id": message_id,
            "response_payload": {
                "messaging_product": "whatsapp",
                "contacts": [{"input": phone, "wa_id": phone}],
                "messages": [{"id": message_id}],
            },
            "error_message": "",
        }
