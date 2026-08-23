from typing import Any

from ..constants import NotificationProviderName
from .base import BaseNotificationProvider


class InAppNotificationProvider(BaseNotificationProvider):
    """In-app database notification inbox provider."""

    @property
    def provider_name(self) -> str:
        return NotificationProviderName.IN_APP

    def send_notification(
        self,
        notification: Any,
        delivery: Any,
    ) -> dict[str, Any]:
        if not notification.recipient_id:
            return {
                "is_success": False,
                "provider_message_id": "",
                "response_payload": {
                    "error": "In-app notifications require an authenticated user recipient."
                },
                "error_message": "Missing authenticated recipient for in-app delivery.",
            }

        return {
            "is_success": True,
            "provider_message_id": f"inapp_{notification.id}",
            "response_payload": {"delivered_to_inbox": True},
            "error_message": "",
        }
