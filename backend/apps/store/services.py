import logging
from typing import Any

from django.db import transaction

from .models import Store, StoreBranding, StoreSettings

logger = logging.getLogger(__name__)


def update_store_details(*, store: Store, **data: Any) -> Store:
    """Update core store attributes."""
    allowed_fields = [
        "name",
        "description",
        "currency",
        "country",
        "timezone",
        "support_email",
        "support_phone",
        "whatsapp_number",
        "is_active",
    ]
    with transaction.atomic():
        updated = False
        for field in allowed_fields:
            if field in data and data[field] is not None:
                setattr(store, field, data[field])
                updated = True

        if updated:
            store.save()
            logger.info("Store details updated for store: %s", store.name)

    return store


def update_store_branding(*, store: Store, **data: Any) -> StoreBranding:
    """Update visual branding theme and assets."""
    branding, _ = StoreBranding.objects.get_or_create(store=store)
    allowed_fields = [
        "primary_color",
        "secondary_color",
        "accent_color",
        "font_family",
        "homepage_configuration",
    ]

    with transaction.atomic():
        updated = False
        for field in allowed_fields:
            if field in data and data[field] is not None:
                setattr(branding, field, data[field])
                updated = True

        if "logo" in data and data["logo"] is not None:
            branding.logo = data["logo"]
            updated = True

        if "favicon" in data and data["favicon"] is not None:
            branding.favicon = data["favicon"]
            updated = True

        if updated:
            branding.save()
            logger.info("Store branding updated for store: %s", store.name)

    return branding


def update_store_settings(*, store: Store, **data: Any) -> StoreSettings:
    """Update feature flags and financial defaults."""
    settings, _ = StoreSettings.objects.get_or_create(store=store)
    allowed_fields = [
        "stripe_enabled",
        "paystack_enabled",
        "cash_on_delivery_enabled",
        "delivery_tracking_enabled",
        "refund_enabled",
        "chatbot_enabled",
        "recommendations_enabled",
        "tax_percentage",
        "free_shipping_threshold",
    ]

    with transaction.atomic():
        updated = False
        for field in allowed_fields:
            if field in data and data[field] is not None:
                setattr(settings, field, data[field])
                updated = True

        if updated:
            settings.save()
            logger.info("Store settings and feature flags updated for store: %s", store.name)

    return settings
