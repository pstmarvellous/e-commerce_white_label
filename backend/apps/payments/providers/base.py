from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any

from apps.orders.models import Order


class BasePaymentProvider(ABC):
    """Abstract interface defining standard operations for payment gateways."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Unique provider identifier (e.g. 'PAYSTACK', 'STRIPE', 'CASH_ON_DELIVERY')."""
        pass

    @abstractmethod
    def initialize_payment(
        self,
        order: Order,
        return_url: str = "",
        callback_url: str = "",
    ) -> dict[str, Any]:
        """
        Initialize transaction session with provider.
        Returns dictionary containing:
        - reference: unique transaction identifier
        - checkout_url: redirect or payment portal URL (if applicable)
        - client_secret: client authorization token (if applicable)
        - metadata: provider-specific response dictionary
        """
        pass

    @abstractmethod
    def verify_payment(
        self,
        reference: str,
        expected_amount: Decimal | None = None,
        expected_currency: str | None = None,
    ) -> dict[str, Any]:
        """
        Perform authoritative server-to-server transaction verification.
        Returns dictionary containing:
        - is_success: bool
        - status: str
        - amount: Decimal
        - currency: str
        - paid_at: datetime | None
        - raw_response: dict
        """
        pass

    @abstractmethod
    def verify_webhook_signature(
        self,
        raw_body: bytes,
        headers: dict[str, Any],
    ) -> bool:
        """Validate cryptographic signature of incoming webhook payload."""
        pass

    @abstractmethod
    def parse_webhook_event(
        self,
        payload: dict[str, Any],
        headers: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Extract normalized event metadata from webhook payload:
        Returns:
        - event_id: str
        - event_type: str
        - reference: str
        - is_successful: bool
        - amount: Decimal | None
        - currency: str | None
        - raw_data: dict
        """
        pass

    @abstractmethod
    def refund_payment(
        self,
        payment: Any,
        amount: Decimal | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        """
        Execute full or partial refund with provider.
        Returns:
        - refund_reference: str
        - amount: Decimal
        - status: str
        - raw_response: dict
        """
        pass
