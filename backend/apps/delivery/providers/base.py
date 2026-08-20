from abc import ABC, abstractmethod
from typing import Any

from apps.orders.models import Order


class BaseDeliveryProvider(ABC):
    """Abstract interface defining standard logistics and parcel operations."""

    @property
    @abstractmethod
    def carrier_name(self) -> str:
        """Unique carrier identifier (e.g. 'MANUAL', 'DHL', 'FEDEX')."""
        pass

    @abstractmethod
    def create_shipment(
        self,
        order: Order,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """
        Register a new consignment with the logistics provider.
        Returns:
        - tracking_number: str
        - label_url: str
        - carrier_reference: str
        - estimated_days: int | None
        - metadata: dict
        """
        pass

    @abstractmethod
    def track_shipment(
        self,
        tracking_number: str,
    ) -> dict[str, Any]:
        """
        Fetch latest checkpoint milestones and status from carrier.
        Returns:
        - status: str
        - location: str
        - events: list[dict]
        - estimated_delivery_date: str | None
        - raw_response: dict
        """
        pass

    @abstractmethod
    def cancel_shipment(
        self,
        shipment: Any,
    ) -> bool:
        """Cancel consignment with carrier."""
        pass
