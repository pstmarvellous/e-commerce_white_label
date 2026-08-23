from decimal import Decimal

import pytest

from apps.accounts.services import register_user
from apps.notifications.constants import (
    DeliveryStatus,
    NotificationChannel,
    NotificationEventType,
    NotificationProviderName,
)
from apps.notifications.models import Notification, NotificationDelivery
from apps.notifications.providers.whatsapp import WhatsAppCloudApiProvider
from apps.notifications.services import (
    create_or_update_template,
    mark_all_notifications_as_read,
    mark_notification_as_read,
    publish_business_event,
    render_template_string,
    send_notification_delivery,
)


@pytest.fixture
def test_user(db):
    user, _, _ = register_user(
        email="notify_user@example.com",
        password="NotifyPassword123!",
        phone_number="+15551234567",
    )
    return user


@pytest.mark.django_db
def test_render_template_string_interpolation():
    template = (
        "Hello {{ customer_name }}, order {{ order_number }} for ${{ total_amount }} is confirmed!"
    )
    context = {
        "customer_name": "Alice",
        "order_number": "ORD-2026-0001",
        "total_amount": Decimal("149.99"),
    }
    rendered = render_template_string(template, context)
    assert rendered == "Hello Alice, order ORD-2026-0001 for $149.99 is confirmed!"


@pytest.mark.django_db
def test_publish_business_event_multi_channel(test_user):
    notifications = publish_business_event(
        event_type=NotificationEventType.ORDER_CREATED,
        context_data={
            "customer_name": "Alice",
            "order_number": "ORD-2026-0001",
            "total_amount": Decimal("85.50"),
        },
        recipient=test_user,
        recipient_email=test_user.email,
        recipient_phone=test_user.phone_number,
        channels=[
            NotificationChannel.IN_APP,
            NotificationChannel.EMAIL,
            NotificationChannel.WHATSAPP,
        ],
    )
    assert len(notifications) == 3

    channels_present = {n.channel for n in notifications}
    assert channels_present == {
        NotificationChannel.IN_APP,
        NotificationChannel.EMAIL,
        NotificationChannel.WHATSAPP,
    }

    # Verify each has a successful initial delivery record
    for n in notifications:
        assert n.deliveries.count() == 1
        delivery = n.deliveries.first()
        assert delivery.status == DeliveryStatus.SENT
        assert delivery.provider_message_id != ""


@pytest.mark.django_db
def test_publish_business_event_with_custom_db_template(test_user):
    create_or_update_template(
        event_type=NotificationEventType.PAYMENT_CONFIRMED,
        channel=NotificationChannel.EMAIL,
        title_template="Custom Receipt - {{ order_number }}",
        body_template="Thank you {{ customer_name }}! We received ${{ total_amount }}.",
    )

    notifications = publish_business_event(
        event_type=NotificationEventType.PAYMENT_CONFIRMED,
        context_data={
            "customer_name": "Alice",
            "order_number": "ORD-9999",
            "total_amount": Decimal("250.00"),
        },
        recipient=test_user,
        recipient_email=test_user.email,
        channels=[NotificationChannel.EMAIL],
    )
    assert len(notifications) == 1
    email_notif = notifications[0]
    assert email_notif.subject == "Custom Receipt - ORD-9999"
    assert email_notif.message == "Thank you Alice! We received $250.00."


@pytest.mark.django_db
def test_whatsapp_provider_simulation_and_message_id(test_user):
    provider = WhatsAppCloudApiProvider()
    assert provider.provider_name == NotificationProviderName.WHATSAPP_CLOUD_API

    notification = Notification.objects.create(
        recipient=test_user,
        recipient_phone="+15551234567",
        event_type=NotificationEventType.ORDER_SHIPPED,
        channel=NotificationChannel.WHATSAPP,
        message="Order shipped!",
    )
    delivery = NotificationDelivery.objects.create(
        notification=notification,
        provider=provider.provider_name,
        status=DeliveryStatus.PENDING,
    )

    result = provider.send_notification(notification=notification, delivery=delivery)
    assert result["is_success"] is True
    assert result["provider_message_id"].startswith("wamid.")


@pytest.mark.django_db
def test_whatsapp_provider_failure_and_retry_count(test_user):
    notification = Notification.objects.create(
        recipient=test_user,
        recipient_phone="0000000000",  # Trigger simulated failure
        event_type=NotificationEventType.ORDER_SHIPPED,
        channel=NotificationChannel.WHATSAPP,
        message="Order shipped!",
    )
    delivery = NotificationDelivery.objects.create(
        notification=notification,
        provider=NotificationProviderName.WHATSAPP_CLOUD_API,
        status=DeliveryStatus.PENDING,
        max_retries=2,
    )

    # First attempt
    deliv_1 = send_notification_delivery(delivery_id=str(delivery.id))
    assert deliv_1.status == DeliveryStatus.PENDING
    assert deliv_1.retry_count == 1

    # Second attempt (exceeds max_retries = 2)
    deliv_2 = send_notification_delivery(delivery_id=str(delivery.id))
    assert deliv_2.status == DeliveryStatus.FAILED
    assert deliv_2.retry_count == 2
    assert "Meta Cloud API rejected" in deliv_2.error_message


@pytest.mark.django_db
def test_duplicate_event_idempotency_protection(test_user):
    idempotency_key = "evt_order_123_created"

    first_batch = publish_business_event(
        event_type=NotificationEventType.ORDER_CREATED,
        context_data={"customer_name": "Alice", "order_number": "ORD-123"},
        recipient=test_user,
        recipient_email=test_user.email,
        channels=[NotificationChannel.EMAIL],
        idempotency_key=idempotency_key,
    )
    assert len(first_batch) == 1
    first_id = first_batch[0].id

    # Second call with same idempotency key returns existing notification without creating duplicates
    second_batch = publish_business_event(
        event_type=NotificationEventType.ORDER_CREATED,
        context_data={"customer_name": "Alice", "order_number": "ORD-123"},
        recipient=test_user,
        recipient_email=test_user.email,
        channels=[NotificationChannel.EMAIL],
        idempotency_key=idempotency_key,
    )
    assert len(second_batch) == 1
    assert second_batch[0].id == first_id
    assert Notification.objects.filter(idempotency_key=f"{idempotency_key}_EMAIL").count() == 1


@pytest.mark.django_db
def test_in_app_mark_as_read_and_mark_all_read(test_user):
    notif_1 = Notification.objects.create(
        recipient=test_user,
        event_type=NotificationEventType.ORDER_CREATED,
        channel=NotificationChannel.IN_APP,
        message="Message 1",
    )
    notif_2 = Notification.objects.create(
        recipient=test_user,
        event_type=NotificationEventType.PAYMENT_CONFIRMED,
        channel=NotificationChannel.IN_APP,
        message="Message 2",
    )

    assert notif_1.is_read is False
    mark_notification_as_read(notification_id=str(notif_1.id), user=test_user)
    notif_1.refresh_from_db()
    assert notif_1.is_read is True
    assert notif_1.read_at is not None

    # Mark remaining read in batch
    count = mark_all_notifications_as_read(user=test_user)
    assert count == 1
    notif_2.refresh_from_db()
    assert notif_2.is_read is True
