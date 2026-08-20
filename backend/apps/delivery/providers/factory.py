from ..constants import DeliveryCarrier
from ..exceptions import DeliveryProviderError
from .base import BaseDeliveryProvider
from .manual import ManualDeliveryProvider

_DELIVERY_REGISTRY: dict[str, type[BaseDeliveryProvider]] = {
    DeliveryCarrier.MANUAL: ManualDeliveryProvider,
    DeliveryCarrier.LOCAL_COURIER: ManualDeliveryProvider,
    DeliveryCarrier.DHL: ManualDeliveryProvider,
    DeliveryCarrier.FEDEX: ManualDeliveryProvider,
    DeliveryCarrier.UPS: ManualDeliveryProvider,
}


def get_delivery_provider(carrier_name: str) -> BaseDeliveryProvider:
    """Resolve and instantiate the delivery carrier provider adapter."""
    normalized = carrier_name.strip().upper()
    provider_cls = _DELIVERY_REGISTRY.get(normalized)
    if not provider_cls:
        raise DeliveryProviderError(f"Unsupported delivery carrier '{carrier_name}'.")
    return provider_cls()
