from abc import ABC, abstractmethod
from typing import Any


class BaseNotificationProvider(ABC):
    """Abstract interface defining standard operations for message delivery channels."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier (e.g. 'WHATSAPP_CLOUD_API', 'EMAIL_DJANGO')."""
        pass

    @abstractmethod
    def send_notification(
        self,
        notification: Any,
        delivery: Any,
    ) -> dict[str, Any]:
        """
        Deliver the notification payload through the external provider.
        Returns dictionary containing:
        - is_success: bool
        - provider_message_id: str
        - response_payload: dict
        - error_message: str | None
        """
        pass
