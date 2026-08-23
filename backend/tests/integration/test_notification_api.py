from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.notifications.constants import (
    DeliveryStatus,
    NotificationChannel,
    NotificationEventType,
    NotificationProviderName,
)
from apps.notifications.models import Notification, NotificationDelivery
from apps.notifications.services import publish_business_event


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(email="admin_notif_api@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(
        email="cust_notif_api@example.com",
        password="CustomerPassword123!",
        phone_number="+15559876543",
    )
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.mark.django_db
def test_customer_in_app_notifications_list_and_read_api(customer_user):
    # Seed 2 in-app notifications
    publish_business_event(
        event_type=NotificationEventType.ORDER_CREATED,
        context_data={
            "customer_name": "Cust",
            "order_number": "ORD-111",
            "total_amount": Decimal("50.00"),
        },
        recipient=customer_user,
        channels=[NotificationChannel.IN_APP],
    )
    publish_business_event(
        event_type=NotificationEventType.ORDER_SHIPPED,
        context_data={
            "customer_name": "Cust",
            "order_number": "ORD-111",
            "carrier": "DHL",
            "tracking_number": "TRK-111",
        },
        recipient=customer_user,
        channels=[NotificationChannel.IN_APP],
    )

    client = APIClient()
    client.force_authenticate(user=customer_user)

    # 1. List in-app notifications
    res = client.get("/api/v1/notifications/")
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["unread_count"] == 2
    assert len(res.json()["data"]["results"]) == 2
    notif_id = res.json()["data"]["results"][0]["id"]

    # 2. Mark one as read
    read_res = client.post(f"/api/v1/notifications/{notif_id}/read/")
    assert read_res.status_code == status.HTTP_200_OK
    assert read_res.json()["data"]["is_read"] is True

    # 3. Check updated unread count
    updated_res = client.get("/api/v1/notifications/")
    assert updated_res.json()["unread_count"] == 1


@pytest.mark.django_db
def test_customer_mark_all_notifications_read_api(customer_user):
    publish_business_event(
        event_type=NotificationEventType.PAYMENT_CONFIRMED,
        context_data={"customer_name": "Cust", "order_number": "ORD-222"},
        recipient=customer_user,
        channels=[NotificationChannel.IN_APP],
    )
    client = APIClient()
    client.force_authenticate(user=customer_user)

    res = client.post("/api/v1/notifications/read-all/")
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["updated_count"] >= 1

    check_res = client.get("/api/v1/notifications/")
    assert check_res.json()["unread_count"] == 0


@pytest.mark.django_db
def test_admin_notifications_list_and_detail_api(store_admin_user, customer_user):
    notifs = publish_business_event(
        event_type=NotificationEventType.ORDER_CREATED,
        context_data={
            "customer_name": "Cust",
            "order_number": "ORD-333",
            "total_amount": Decimal("120.00"),
        },
        recipient=customer_user,
        recipient_email=customer_user.email,
        recipient_phone=customer_user.phone_number,
        channels=[
            NotificationChannel.IN_APP,
            NotificationChannel.EMAIL,
            NotificationChannel.WHATSAPP,
        ],
    )
    email_notif = next(n for n in notifs if n.channel == NotificationChannel.EMAIL)

    client = APIClient()
    client.force_authenticate(user=store_admin_user)

    # 1. Admin list with channel filter
    list_res = client.get("/api/v1/notifications/admin/?channel=EMAIL")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1

    # 2. Admin view detail with delivery audit records
    detail_res = client.get(f"/api/v1/notifications/admin/{email_notif.id}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert len(detail_res.json()["data"]["deliveries"]) == 1
    assert detail_res.json()["data"]["deliveries"][0]["status"] == DeliveryStatus.SENT


@pytest.mark.django_db
def test_admin_templates_crud_api(store_admin_user):
    client = APIClient()
    client.force_authenticate(user=store_admin_user)

    # 1. Create template
    create_res = client.post(
        "/api/v1/notifications/admin/templates/",
        {
            "event_type": NotificationEventType.ORDER_SHIPPED,
            "channel": NotificationChannel.WHATSAPP,
            "body_template": "Order {{ order_number }} shipped via {{ carrier }}.",
            "whatsapp_template_name": "order_shipped_v1",
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    template_id = create_res.json()["data"]["id"]

    # 2. List templates
    list_res = client.get("/api/v1/notifications/admin/templates/")
    assert list_res.status_code == status.HTTP_200_OK
    assert len(list_res.json()["data"]) >= 1

    # 3. Patch template
    patch_res = client.patch(
        f"/api/v1/notifications/admin/templates/{template_id}/",
        {"body_template": "Updated: Order {{ order_number }} shipped via {{ carrier }}."},
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert "Updated:" in patch_res.json()["data"]["body_template"]


@pytest.mark.django_db
def test_admin_delivery_retry_api(store_admin_user, customer_user):
    notif = Notification.objects.create(
        recipient=customer_user,
        recipient_phone="+15559876543",
        event_type=NotificationEventType.ORDER_CREATED,
        channel=NotificationChannel.WHATSAPP,
        message="Hello WhatsApp",
    )
    delivery = NotificationDelivery.objects.create(
        notification=notif,
        provider=NotificationProviderName.WHATSAPP_CLOUD_API,
        status=DeliveryStatus.FAILED,
        retry_count=1,
    )

    client = APIClient()
    client.force_authenticate(user=store_admin_user)

    retry_res = client.post(f"/api/v1/notifications/admin/deliveries/{delivery.id}/retry/")
    assert retry_res.status_code == status.HTTP_200_OK
    assert retry_res.json()["data"]["status"] == DeliveryStatus.SENT


@pytest.mark.django_db
def test_whatsapp_webhook_verification_and_status_updates(customer_user):
    client = APIClient()

    # 1. Verification Challenge
    verify_res = client.get(
        "/api/v1/notifications/whatsapp/webhook/",
        {
            "hub.mode": "subscribe",
            "hub.verify_token": "commerceforge_whatsapp_verify",
            "hub.challenge": "1234567890",
        },
    )
    assert verify_res.status_code == 200
    assert verify_res.content.decode("utf-8") == "1234567890"

    # 2. Status Delivery Webhook
    notif = Notification.objects.create(
        recipient=customer_user,
        recipient_phone="+15559876543",
        event_type=NotificationEventType.ORDER_CREATED,
        channel=NotificationChannel.WHATSAPP,
        message="Hello",
    )
    delivery = NotificationDelivery.objects.create(
        notification=notif,
        provider=NotificationProviderName.WHATSAPP_CLOUD_API,
        provider_message_id="wamid.test_status_123",
        status=DeliveryStatus.SENT,
    )

    webhook_payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "statuses": [
                                {
                                    "id": "wamid.test_status_123",
                                    "status": "delivered",
                                    "timestamp": "1700000000",
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    post_res = client.post(
        "/api/v1/notifications/whatsapp/webhook/", webhook_payload, format="json"
    )
    assert post_res.status_code == status.HTTP_200_OK
    assert post_res.json()["processed_updates"] == 1

    delivery.refresh_from_db()
    assert delivery.status == DeliveryStatus.DELIVERED


@pytest.mark.django_db
def test_notification_api_authorization_protection(customer_user):
    client = APIClient()

    # Unauthenticated rejected
    unauth = client.get("/api/v1/notifications/admin/")
    assert unauth.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # Customer role forbidden from admin endpoints
    client.force_authenticate(user=customer_user)
    cust_forbidden = client.get("/api/v1/notifications/admin/")
    assert cust_forbidden.status_code == status.HTTP_403_FORBIDDEN
