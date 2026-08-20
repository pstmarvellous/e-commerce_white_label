from typing import Any

from .models import Store, StoreBranding, StoreSettings


def get_active_store() -> Store:
    """Retrieve the single active store instance or initialize default."""
    store = Store.objects.filter(is_active=True).select_related("branding", "settings").first()
    if not store:
        store = Store.objects.first()
    if not store:
        store = Store.objects.create(name="CommerceForge Store", slug="default-store")
        StoreBranding.objects.create(store=store)
        StoreSettings.objects.create(store=store)
    return store


def get_public_store_configuration() -> dict[str, Any]:
    """Retrieve safe, public-facing store configuration for client apps."""
    store = get_active_store()
    branding, _ = StoreBranding.objects.get_or_create(store=store)
    settings, _ = StoreSettings.objects.get_or_create(store=store)

    return {
        "store": {
            "name": store.name,
            "description": store.description,
            "currency": store.currency,
            "country": store.country,
            "timezone": store.timezone,
            "support_email": store.support_email,
            "support_phone": store.support_phone,
            "whatsapp_number": store.whatsapp_number,
        },
        "branding": {
            "logo": branding.logo.url if branding.logo else None,
            "favicon": branding.favicon.url if branding.favicon else None,
            "primary_color": branding.primary_color,
            "secondary_color": branding.secondary_color,
            "accent_color": branding.accent_color,
            "font_family": branding.font_family,
            "homepage_configuration": branding.homepage_configuration,
        },
        "features": {
            "stripe_enabled": settings.stripe_enabled,
            "paystack_enabled": settings.paystack_enabled,
            "cash_on_delivery_enabled": settings.cash_on_delivery_enabled,
            "delivery_tracking_enabled": settings.delivery_tracking_enabled,
            "refund_enabled": settings.refund_enabled,
            "chatbot_enabled": settings.chatbot_enabled,
            "recommendations_enabled": settings.recommendations_enabled,
            "free_shipping_threshold": float(settings.free_shipping_threshold),
        },
    }
