import pytest

from apps.store.selectors import get_active_store, get_public_store_configuration
from apps.store.services import (
    update_store_branding,
    update_store_details,
    update_store_settings,
)


@pytest.mark.django_db
def test_get_active_store_creates_default():
    store = get_active_store()
    assert store is not None
    assert store.currency == "USD"
    assert hasattr(store, "branding")
    assert hasattr(store, "settings")


@pytest.mark.django_db
def test_update_store_services():
    store = get_active_store()

    # Update details
    update_store_details(
        store=store,
        name="Apex Threads Clothing",
        currency="GBP",
        country="United Kingdom",
    )
    assert store.name == "Apex Threads Clothing"
    assert store.currency == "GBP"

    # Update branding
    branding = update_store_branding(
        store=store,
        primary_color="#1E293B",
        font_family="Outfit, sans-serif",
    )
    assert branding.primary_color == "#1E293B"
    assert branding.font_family == "Outfit, sans-serif"

    # Update feature flags
    settings = update_store_settings(
        store=store,
        paystack_enabled=True,
        chatbot_enabled=False,
    )
    assert settings.paystack_enabled is True
    assert settings.chatbot_enabled is False


@pytest.mark.django_db
def test_public_store_configuration_structure():
    store = get_active_store()
    update_store_details(store=store, name="Nova Electronics")
    update_store_branding(store=store, primary_color="#0A0A0A")

    config = get_public_store_configuration()
    assert config["store"]["name"] == "Nova Electronics"
    assert config["branding"]["primary_color"] == "#0A0A0A"
    assert "stripe_enabled" in config["features"]
    assert "paystack_enabled" in config["features"]
