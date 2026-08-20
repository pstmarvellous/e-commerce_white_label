from ..constants import PaymentProviderName
from ..exceptions import PaymentProviderError
from .base import BasePaymentProvider
from .cod import CashOnDeliveryProvider
from .paystack import PaystackProvider
from .stripe import StripeProvider

_PROVIDER_REGISTRY: dict[str, type[BasePaymentProvider]] = {
    PaymentProviderName.PAYSTACK: PaystackProvider,
    PaymentProviderName.STRIPE: StripeProvider,
    PaymentProviderName.CASH_ON_DELIVERY: CashOnDeliveryProvider,
}


def get_payment_provider(provider_name: str) -> BasePaymentProvider:
    """Factory function returning the instantiated provider for the given provider key."""
    normalized = provider_name.strip().upper()
    provider_cls = _PROVIDER_REGISTRY.get(normalized)
    if not provider_cls:
        raise PaymentProviderError(f"Unsupported payment provider '{provider_name}'.")
    return provider_cls()
