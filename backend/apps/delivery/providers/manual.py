import secrets
import uuid
from datetime import timedelta
from typing import Any

from django.utils import timezone

from apps.orders.models import Order

from ..constants import DeliveryCarrier, ShipmentStatus
from .base import BaseDeliveryProvider


class ManualDeliveryProvider(BaseDeliveryProvider):
    """Default in-house / manual delivery carrier provider."""

    @property
    def carrier_name(self) -> str:
        return DeliveryCarrier.MANUAL

    def generate_tracking_number(self) -> str:
        today_str = timezone.now().strftime("%Y%m%d")
        random_suffix = secrets.token_hex(3).upper()
        return f"TRK-{today_str}-{random_suffix}"

    def create_shipment(
        self,
        order: Order,
        **kwargs: Any,
    ) -> dict[str, Any]:
        tracking_number = self.generate_tracking_number()
        estimated_date = (timezone.now() + timedelta(days=3)).date()

        return {
            "tracking_number": tracking_number,
            "label_url": "",
            "carrier_reference": f"man_{uuid.uuid4().hex[:10]}",
            "estimated_delivery_date": estimated_date,
            "metadata": {
                "order_number": order.order_number,
                "delivery_option": order.delivery_option,
                "carrier": self.carrier_name,
            },
        }

    def track_shipment(
        self,
        tracking_number: str,
    ) -> dict[str, Any]:
        return {
            "status": ShipmentStatus.IN_TRANSIT,
            "location": "Local Dispatch Center",
            "events": [
                {
                    "status": ShipmentStatus.PROCESSING,
                    "location": "Warehouse Fulfillment",
                    "description": "Order packed and ready for carrier pickup.",
                }
            ],
            "estimated_delivery_date": None,
            "raw_response": {"tracking_number": tracking_number},
        }

    def cancel_shipment(
        self,
        shipment: Any,
    ) -> bool:
        return True
