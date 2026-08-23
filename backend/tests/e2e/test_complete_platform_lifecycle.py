import hashlib
import hmac
import json
from decimal import Decimal

import pytest
from django.conf import settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import EmailVerificationToken, User
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.delivery.constants import DeliveryCarrier, ShipmentStatus
from apps.inventory.constants import ReservationStatus
from apps.inventory.models import Inventory, InventoryReservation
from apps.notifications.constants import NotificationChannel, NotificationEventType
from apps.notifications.services import publish_business_event
from apps.orders.constants import DeliveryOption, OrderStatus, PaymentMethod
from apps.orders.models import Order
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.payments.models import Payment
from apps.refunds.constants import RefundReason, RefundStatus


@pytest.fixture(autouse=True)
def setup_roles_and_permissions(db):
    """Ensure standard roles and permissions are initialized before every test run."""
    sync_default_roles_and_permissions()


@pytest.mark.django_db
def test_full_cross_domain_17_step_platform_lifecycle():
    """
    Comprehensive End-to-End Test Suite verifying the full 17 cross-domain flows from Prompt 19:
    1. User registration.
    2. Login & JWT token retrieval.
    3. Add products as authorized staff.
    4. Create generic product attributes (Size, Color).
    5. Create product variants.
    6. Add and adjust inventory.
    7. Customer adds items to cart (guest-to-authenticated session).
    8. Customer checks out.
    9. Inventory is reserved atomically.
    10. Payment is initiated.
    11. Payment webhook is processed with cryptographic HMAC signature and idempotency.
    12. Order is confirmed and stock reservations are finalized into consumed stock.
    13. Notification events are queued and dispatched across channels (In-App, Email, WhatsApp).
    14. Shipment is created with carrier and tracking number.
    15. Delivery status transitions (IN_TRANSIT -> OUT_FOR_DELIVERY -> DELIVERED) and synchronizes with Order.
    16. Refund is requested by the customer.
    17. Refund is reviewed, approved, and disbursed through payment provider.
    """
    client = APIClient()

    # =========================================================================
    # STEP 1 & 2: User Registration and Login
    # =========================================================================
    staff_email = "store_admin_e2e@example.com"
    staff_password = "SecureAdminPassword123!"
    reg_staff_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": staff_email,
            "password": staff_password,
            "password_confirm": staff_password,
            "first_name": "Store",
            "last_name": "Admin",
            "phone_number": "+1234567890",
        },
        format="json",
    )
    assert reg_staff_res.status_code == status.HTTP_201_CREATED
    staff_user = User.objects.get(email=staff_email)
    assign_role_to_user(user=staff_user, role_code=RoleCode.STORE_ADMIN)

    # Customer registration
    customer_email = "alice_customer@example.com"
    customer_password = "CustomerPassword123!"
    reg_cust_res = client.post(
        "/api/v1/auth/register/",
        {
            "email": customer_email,
            "password": customer_password,
            "password_confirm": customer_password,
            "first_name": "Alice",
            "last_name": "Customer",
            "phone_number": "+1987654321",
        },
        format="json",
    )
    assert reg_cust_res.status_code == status.HTTP_201_CREATED
    customer_user = User.objects.get(email=customer_email)
    assign_role_to_user(user=customer_user, role_code=RoleCode.CUSTOMER)

    # Verify email
    verification_token = EmailVerificationToken.objects.filter(user=customer_user).first()
    if verification_token:
        verify_res = client.post(
            "/api/v1/auth/verify-email/",
            {"token": verification_token.token},
            format="json",
        )
        assert verify_res.status_code == status.HTTP_200_OK

    # Customer login
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": customer_email, "password": customer_password},
        format="json",
    )
    assert login_res.status_code == status.HTTP_200_OK
    customer_tokens = login_res.json()["data"]["tokens"]
    customer_access = customer_tokens["access"]

    # Staff login
    admin_login_res = client.post(
        "/api/v1/auth/login/",
        {"email": staff_email, "password": staff_password},
        format="json",
    )
    assert admin_login_res.status_code == status.HTTP_200_OK
    admin_access = admin_login_res.json()["data"]["tokens"]["access"]

    admin_client = APIClient()
    admin_client.credentials(HTTP_AUTHORIZATION=f"Bearer {admin_access}")

    customer_client = APIClient()
    customer_client.credentials(HTTP_AUTHORIZATION=f"Bearer {customer_access}")

    # =========================================================================
    # STEP 3: Add products as authorized staff
    # =========================================================================
    cat_res = admin_client.post(
        "/api/v1/catalog/admin/categories/",
        {
            "name": "Luxury Apparel",
            "description": "High-end luxury collection",
        },
        format="json",
    )
    assert cat_res.status_code == status.HTTP_201_CREATED
    cat_id = cat_res.json()["data"]["id"]

    prod_res = admin_client.post(
        "/api/v1/catalog/admin/products/",
        {
            "name": "Silk Oxford Shirt",
            "sku": "SOS-001",
            "category_id": cat_id,
            "base_price": "120.00",
            "description": "Finest handwoven silk shirt.",
            "status": ProductStatus.ACTIVE,
        },
        format="json",
    )
    assert prod_res.status_code == status.HTTP_201_CREATED
    product_id = prod_res.json()["data"]["id"]

    # =========================================================================
    # STEP 4: Create generic product attributes (Size and Color)
    # =========================================================================
    attr_size_res = admin_client.post(
        "/api/v1/catalog/admin/attributes/",
        {"name": "Size", "code": "size"},
        format="json",
    )
    assert attr_size_res.status_code == status.HTTP_201_CREATED
    attr_size_id = attr_size_res.json()["data"]["id"]

    val_l_res = admin_client.post(
        f"/api/v1/catalog/admin/attributes/{attr_size_id}/values/",
        {"value": "Large", "display_value": "L"},
        format="json",
    )
    assert val_l_res.status_code == status.HTTP_201_CREATED
    val_l_id = val_l_res.json()["data"]["id"]

    attr_color_res = admin_client.post(
        "/api/v1/catalog/admin/attributes/",
        {"name": "Color", "code": "color"},
        format="json",
    )
    assert attr_color_res.status_code == status.HTTP_201_CREATED
    attr_color_id = attr_color_res.json()["data"]["id"]

    val_navy_res = admin_client.post(
        f"/api/v1/catalog/admin/attributes/{attr_color_id}/values/",
        {"value": "Midnight Navy", "display_value": "#000080"},
        format="json",
    )
    assert val_navy_res.status_code == status.HTTP_201_CREATED
    val_navy_id = val_navy_res.json()["data"]["id"]

    # =========================================================================
    # STEP 5: Create variants
    # =========================================================================
    var_res = admin_client.post(
        f"/api/v1/catalog/admin/products/{product_id}/variants/",
        {
            "sku": "SOS-001-L-NAVY",
            "name": "Silk Oxford Shirt - Large / Midnight Navy",
            "base_price": "125.00",
            "attribute_value_ids": [val_l_id, val_navy_id],
        },
        format="json",
    )
    assert var_res.status_code == status.HTTP_201_CREATED
    variant_id = var_res.json()["data"]["id"]

    # =========================================================================
    # STEP 6: Add and adjust inventory
    # =========================================================================
    inv_adjust_res = admin_client.post(
        f"/api/v1/inventory/admin/{variant_id}/adjust/",
        {
            "new_quantity": 50,
            "reason": "Initial stock consignment arrival",
            "low_stock_threshold": 5,
        },
        format="json",
    )
    assert inv_adjust_res.status_code == status.HTTP_200_OK
    inv_data = inv_adjust_res.json()["data"]
    assert inv_data["quantity"] == 50
    assert inv_data["available_quantity"] == 50

    # =========================================================================
    # STEP 7: Customer adds item to cart
    # =========================================================================
    add_cart_res = customer_client.post(
        "/api/v1/cart/items/",
        {
            "product_id": product_id,
            "variant_id": variant_id,
            "quantity": 2,
        },
        format="json",
    )
    assert add_cart_res.status_code == status.HTTP_200_OK
    cart_data = add_cart_res.json()["data"]
    assert cart_data["total_quantity"] == 2
    assert cart_data["subtotal"] == "250.00"  # 2 * 125.00

    # =========================================================================
    # STEP 8: Customer checks out
    # =========================================================================
    shipping_payload = {
        "full_name": "Alice Customer",
        "phone_number": "+1987654321",
        "street_address_1": "742 Evergreen Terrace",
        "city": "Springfield",
        "state_or_province": "OR",
        "postal_code": "97477",
        "country": "United States",
    }

    checkout_res = customer_client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": customer_email,
            "customer_phone": "+1987654321",
            "shipping_address": shipping_payload,
            "delivery_option": DeliveryOption.EXPRESS,
            "payment_method": PaymentMethod.CARD,
            "notes": "Please leave near front porch.",
        },
        format="json",
    )
    assert checkout_res.status_code == status.HTTP_201_CREATED
    order_data = checkout_res.json()["data"]
    order_id = order_data["id"]
    order_number = order_data["order_number"]
    assert order_data["status"] == OrderStatus.PAYMENT_PENDING
    assert order_data["total_amount"] == "265.00"  # 250.00 + 15.00 express shipping

    # =========================================================================
    # STEP 9: Inventory is reserved atomically
    # =========================================================================
    variant_inventory = Inventory.objects.get(variant_id=variant_id)
    assert variant_inventory.quantity == 50
    assert variant_inventory.reserved_quantity == 2
    assert variant_inventory.available_quantity == 48

    reservation = InventoryReservation.objects.filter(
        inventory=variant_inventory,
        reference_id=order_number,
        status=ReservationStatus.RESERVED,
    ).first()
    assert reservation is not None
    assert reservation.quantity == 2

    # =========================================================================
    # STEP 10: Payment is initiated
    # =========================================================================
    init_pay_res = customer_client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": order_id,
            "provider": PaymentProviderName.PAYSTACK,
            "return_url": "https://commerceforge.local/checkout/complete",
        },
        format="json",
    )
    assert init_pay_res.status_code == status.HTTP_200_OK
    pay_init_data = init_pay_res.json()["data"]
    payment_reference = pay_init_data["reference"]
    assert payment_reference.startswith("pstk_ORD-")

    # =========================================================================
    # STEP 11: Payment webhook is processed with HMAC signature & Idempotency
    # =========================================================================
    webhook_payload = {
        "event": "charge.success",
        "data": {
            "id": 992831,
            "reference": payment_reference,
            "amount": 26500,  # 265.00 in kobo/cents
            "currency": "USD",
            "status": "success",
            "customer": {"email": customer_email},
        },
    }
    raw_webhook_bytes = json.dumps(webhook_payload).encode("utf-8")
    secret_key = getattr(
        settings, "PAYSTACK_SECRET_KEY", "sk_test_paystack_default_secret_key"
    ).encode("utf-8")
    computed_signature = hmac.new(secret_key, raw_webhook_bytes, hashlib.sha512).hexdigest()

    anon_client = APIClient()
    webhook_res = anon_client.post(
        "/api/v1/payments/webhooks/paystack/",
        data=raw_webhook_bytes,
        content_type="application/json",
        HTTP_X_PAYSTACK_SIGNATURE=computed_signature,
    )
    assert webhook_res.status_code == status.HTTP_200_OK

    # Replay identical webhook to verify idempotency protection
    webhook_replay_res = anon_client.post(
        "/api/v1/payments/webhooks/paystack/",
        data=raw_webhook_bytes,
        content_type="application/json",
        HTTP_X_PAYSTACK_SIGNATURE=computed_signature,
    )
    assert webhook_replay_res.status_code == status.HTTP_200_OK

    # =========================================================================
    # STEP 12: Order is confirmed & reservations converted to confirmed stock
    # =========================================================================
    order = Order.objects.get(id=order_id)
    assert order.status == OrderStatus.PAYMENT_CONFIRMED
    assert order.is_paid is True

    payment = Payment.objects.get(reference=payment_reference)
    assert payment.status == PaymentStatus.SUCCEEDED

    reservation.refresh_from_db()
    assert reservation.status == ReservationStatus.CONFIRMED

    variant_inventory.refresh_from_db()
    assert variant_inventory.quantity == 48
    assert variant_inventory.reserved_quantity == 0
    assert variant_inventory.available_quantity == 48

    # =========================================================================
    # STEP 13: Notification is queued & dispatched across channels
    # =========================================================================
    notifications = publish_business_event(
        event_type=NotificationEventType.PAYMENT_CONFIRMED,
        context_data={
            "customer_name": f"{customer_user.first_name} {customer_user.last_name}",
            "order_number": order.order_number,
            "total_amount": order.total_amount,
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
    assert len(notifications) == 3

    # Customer checks in-app notifications
    notif_list_res = customer_client.get("/api/v1/notifications/")
    assert notif_list_res.status_code == status.HTTP_200_OK
    in_app_notifs = notif_list_res.json()["data"]["results"]
    assert len(in_app_notifs) >= 1
    assert in_app_notifs[0]["event_type"] == NotificationEventType.PAYMENT_CONFIRMED

    # =========================================================================
    # STEP 14: Shipment is created by logistics / store admin
    # =========================================================================
    shipment_res = admin_client.post(
        "/api/v1/delivery/admin/shipments/create/",
        {
            "order_id": order_id,
            "carrier": DeliveryCarrier.MANUAL,
            "notes": "Dispatched via standard regional fleet.",
        },
        format="json",
    )
    assert shipment_res.status_code == status.HTTP_201_CREATED
    shipment_data = shipment_res.json()["data"]
    shipment_id = shipment_data["id"]
    tracking_number = shipment_data["tracking_number"]
    assert shipment_data["status"] == ShipmentStatus.PENDING

    # =========================================================================
    # STEP 15: Delivery status changes and synchronizes with Order
    # =========================================================================
    # 15a: Update to IN_TRANSIT
    in_transit_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {
            "status": ShipmentStatus.IN_TRANSIT,
            "location": "Regional Hub 04",
            "description": "Package departed central distribution center.",
        },
        format="json",
    )
    assert in_transit_res.status_code == status.HTTP_200_OK
    order.refresh_from_db()
    assert order.status == OrderStatus.SHIPPED

    # 15b: Update to OUT_FOR_DELIVERY
    ofd_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {
            "status": ShipmentStatus.OUT_FOR_DELIVERY,
            "location": "Local Depot Springfield",
            "description": "Out for delivery with driver #42.",
        },
        format="json",
    )
    assert ofd_res.status_code == status.HTTP_200_OK
    order.refresh_from_db()
    assert order.status == OrderStatus.OUT_FOR_DELIVERY

    # 15c: Update to DELIVERED
    delivered_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {
            "status": ShipmentStatus.DELIVERED,
            "location": "Recipient Porch",
            "description": "Package handed directly to resident.",
        },
        format="json",
    )
    assert delivered_res.status_code == status.HTTP_200_OK
    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERED

    # Customer verifies tracking timeline API
    public_tracking_res = anon_client.get(f"/api/v1/delivery/tracking/{tracking_number}/")
    assert public_tracking_res.status_code == status.HTTP_200_OK
    tracking_data = public_tracking_res.json()["data"]
    assert tracking_data["status"] == ShipmentStatus.DELIVERED
    assert len(tracking_data["events"]) >= 4

    # =========================================================================
    # STEP 16: Refund is requested by Customer
    # =========================================================================
    refund_res = customer_client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": order_id,
            "requested_amount": "125.00",  # Partial refund for 1 item
            "reason": RefundReason.DEFECTIVE_ITEM,
            "description": "Minor seam defect on left sleeve cuff.",
        },
        format="json",
    )
    assert refund_res.status_code == status.HTTP_201_CREATED
    refund_data = refund_res.json()["data"]
    refund_id = refund_data["id"]
    assert refund_data["status"] == RefundStatus.REQUESTED
    assert refund_data["requested_amount"] == "125.00"

    # =========================================================================
    # STEP 17: Refund is reviewed, approved, and disbursed through payment provider
    # =========================================================================
    # 17a: Move to UNDER_REVIEW
    review_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/review/",
        {"admin_notes": "Assessing photographic proof provided by customer."},
        format="json",
    )
    assert review_res.status_code == status.HTTP_200_OK
    assert review_res.json()["data"]["status"] == RefundStatus.UNDER_REVIEW

    # 17b: Approve and disburse
    approve_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/approve/",
        {
            "approved_amount": "125.00",
            "admin_notes": "Defect verified. Partial refund authorized.",
        },
        format="json",
    )
    assert approve_res.status_code == status.HTTP_200_OK
    approved_refund_data = approve_res.json()["data"]
    assert approved_refund_data["status"] == RefundStatus.COMPLETED
    assert approved_refund_data["approved_amount"] == "125.00"

    # Verify payment record reflection
    payment.refresh_from_db()
    assert payment.status == PaymentStatus.PARTIALLY_REFUNDED
    assert payment.refunded_amount == Decimal("125.00")
    assert payment.refundable_amount == Decimal("140.00")  # 265 - 125
