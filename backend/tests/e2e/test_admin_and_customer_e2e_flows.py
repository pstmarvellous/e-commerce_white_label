from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product, ProductAttribute, ProductAttributeValue, ProductVariant
from apps.chatbot.constants import TicketStatus
from apps.chatbot.models import SupportTicket
from apps.delivery.constants import DeliveryCarrier, ShipmentStatus
from apps.delivery.models import Shipment
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import DeliveryOption, OrderStatus, PaymentMethod
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.refunds.constants import RefundReason, RefundStatus


@pytest.fixture(autouse=True)
def setup_roles_and_permissions(db):
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin():
    user, _, _ = register_user(email="admin_journey@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user():
    user, _, _ = register_user(
        email="customer_journey@example.com", password="CustomerPassword123!"
    )
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def catalog_sample():
    prod = Product.objects.create(
        name="Noise Cancelling Headphones",
        slug="noise-cancelling-headphones",
        sku="NCH-100",
        base_price=Decimal("199.99"),
        status=ProductStatus.ACTIVE,
        is_featured=True,
    )
    attr_color = ProductAttribute.objects.create(name="Color", code="color")
    val_black = ProductAttributeValue.objects.create(attribute=attr_color, value="Matte Black")
    val_silver = ProductAttributeValue.objects.create(attribute=attr_color, value="Silver")

    var_black = ProductVariant.objects.create(
        product=prod,
        sku="NCH-100-BLK",
        name="Noise Cancelling Headphones - Matte Black",
        base_price=Decimal("199.99"),
    )
    var_black.attribute_values.create(attribute_value=val_black)
    get_or_create_inventory(variant=var_black, quantity=25)

    var_silver = ProductVariant.objects.create(
        product=prod,
        sku="NCH-100-SLV",
        name="Noise Cancelling Headphones - Silver",
        base_price=Decimal("219.99"),
    )
    var_silver.attribute_values.create(attribute_value=val_silver)
    get_or_create_inventory(variant=var_silver, quantity=10)

    return {"product": prod, "black_variant": var_black, "silver_variant": var_silver}


@pytest.mark.django_db
def test_customer_complete_storefront_journey(customer_user, catalog_sample):
    """
    Test the complete customer journey:
    Register -> Login -> Browse catalog -> Select variant -> Add to cart -> Checkout ->
    Simulate Stripe Payment -> View Order Detail -> Track Shipment -> Request Refund -> Chat with AI Bot.
    """
    client = APIClient()
    client.force_authenticate(user=customer_user)

    # 1. Browse Catalog
    browse_res = client.get("/api/v1/catalog/products/?search=Headphones")
    assert browse_res.status_code == status.HTTP_200_OK
    assert browse_res.json()["data"]["count"] == 1

    # 2. View Product Details and Variants
    detail_res = client.get("/api/v1/catalog/products/noise-cancelling-headphones/")
    assert detail_res.status_code == status.HTTP_200_OK
    product_data = detail_res.json()["data"]
    assert len(product_data["variants"]) == 2

    # 3. Add Selected Variant to Cart
    selected_variant = catalog_sample["silver_variant"]
    add_cart_res = client.post(
        "/api/v1/cart/items/",
        {
            "product_id": str(catalog_sample["product"].id),
            "variant_id": str(selected_variant.id),
            "quantity": 1,
        },
        format="json",
    )
    assert add_cart_res.status_code == status.HTTP_200_OK
    assert add_cart_res.json()["data"]["total_quantity"] == 1
    assert add_cart_res.json()["data"]["subtotal"] == "219.99"

    # 4. Checkout Order
    shipping_address = {
        "full_name": "Customer Journey User",
        "phone_number": "+1555123456",
        "street_address_1": "100 Innovation Way",
        "city": "San Francisco",
        "state_or_province": "CA",
        "postal_code": "94107",
        "country": "United States",
    }
    checkout_res = client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": customer_user.email,
            "shipping_address": shipping_address,
            "delivery_option": DeliveryOption.STANDARD,
            "payment_method": PaymentMethod.CARD,
        },
        format="json",
    )
    assert checkout_res.status_code == status.HTTP_201_CREATED
    order_data = checkout_res.json()["data"]
    order_id = order_data["id"]
    order_number = order_data["order_number"]
    assert order_data["total_amount"] == "224.99"  # 219.99 + 5.00

    # 5. Stripe Payment Simulation
    init_pay_res = client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": order_id,
            "provider": PaymentProviderName.STRIPE,
        },
        format="json",
    )
    assert init_pay_res.status_code == status.HTTP_200_OK
    stripe_init_data = init_pay_res.json()["data"]
    payment_ref = stripe_init_data["reference"]

    # Verify payment server-to-server
    verify_res = client.post(
        "/api/v1/payments/verify/",
        {"reference": payment_ref, "provider": PaymentProviderName.STRIPE},
        format="json",
    )
    assert verify_res.status_code == status.HTTP_200_OK
    assert verify_res.json()["data"]["status"] == PaymentStatus.SUCCEEDED

    # 6. Customer views order history & details
    orders_list_res = client.get("/api/v1/orders/")
    assert orders_list_res.status_code == status.HTTP_200_OK
    assert orders_list_res.json()["data"]["count"] == 1

    order_detail_res = client.get(f"/api/v1/orders/{order_id}/")
    assert order_detail_res.status_code == status.HTTP_200_OK
    assert order_detail_res.json()["data"]["status"] == OrderStatus.PAYMENT_CONFIRMED

    # 7. Logistics dispatches shipment
    shipment = Shipment.objects.create(
        order_id=order_id,
        tracking_number=f"TRK-STRIPE-{order_number}",
        carrier=DeliveryCarrier.MANUAL,
        status=ShipmentStatus.IN_TRANSIT,
        shipped_at=timezone.now(),
        shipping_address_snapshot=shipping_address,
    )
    shipment.events.create(
        status=ShipmentStatus.IN_TRANSIT,
        location="Bay Area Logistics Hub",
        description="Consignment in transit to local carrier.",
    )

    # Customer tracks shipment
    track_res = client.get(f"/api/v1/delivery/tracking/{shipment.tracking_number}/")
    assert track_res.status_code == status.HTTP_200_OK
    assert track_res.json()["data"]["status"] == ShipmentStatus.IN_TRANSIT

    # 8. Customer requests refund
    refund_res = client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": order_id,
            "requested_amount": "224.99",
            "reason": RefundReason.CHANGED_MIND,
            "description": "Found alternative solution before dispatch.",
        },
        format="json",
    )
    assert refund_res.status_code == status.HTTP_201_CREATED
    assert refund_res.json()["data"]["status"] == RefundStatus.REQUESTED

    # 9. Customer uses Support Chatbot
    chat_init_res = client.post(
        "/api/v1/chatbot/sessions/",
        {"customer_email": customer_user.email},
        format="json",
    )
    assert chat_init_res.status_code == status.HTTP_200_OK
    session_id = chat_init_res.json()["session"]["id"]

    # Customer sends message asking about products
    msg_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/messages/send/",
        {"content": "What headphones do you have?"},
        format="json",
    )
    assert msg_res.status_code == status.HTTP_200_OK
    assert len(msg_res.json()["reply"]["content"]) > 0

    # Customer asks for order status via chatbot
    order_msg_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/messages/send/",
        {"content": f"Can you check order {order_number}?"},
        format="json",
    )
    assert order_msg_res.status_code == status.HTTP_200_OK

    # Customer escalates to human support
    escalate_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/escalate/",
        {
            "subject": "Inquiry regarding refund timeline",
            "description": "Customer requested human review for order refund speed.",
        },
        format="json",
    )
    assert escalate_res.status_code == status.HTTP_201_CREATED
    assert escalate_res.json()["ticket"]["status"] == TicketStatus.OPEN


@pytest.mark.django_db
def test_admin_backoffice_operations_journey(store_admin, customer_user, catalog_sample):
    """
    Test Admin Backoffice Journey:
    Admin Login -> Manage Catalog -> Configure Stock -> Process Orders ->
    Create Shipments -> Review & Reject/Approve Refunds -> Manage Support Tickets.
    """
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin)

    # 1. Admin creates product with attribute variant
    prod_res = admin_client.post(
        "/api/v1/catalog/admin/products/",
        {
            "name": "Mechanical Keyboard",
            "sku": "KB-PRO",
            "base_price": "89.99",
            "status": ProductStatus.ACTIVE,
        },
        format="json",
    )
    assert prod_res.status_code == status.HTTP_201_CREATED
    prod_id = prod_res.json()["data"]["id"]

    attr_res = admin_client.post(
        "/api/v1/catalog/admin/attributes/",
        {"name": "Switch Type", "code": "switch-type"},
        format="json",
    )
    assert attr_res.status_code == status.HTTP_201_CREATED
    attr_id = attr_res.json()["data"]["id"]

    val_res = admin_client.post(
        f"/api/v1/catalog/admin/attributes/{attr_id}/values/",
        {"value": "Red Linear Switch", "display_value": "Red"},
        format="json",
    )
    assert val_res.status_code == status.HTTP_201_CREATED
    val_id = val_res.json()["data"]["id"]

    var_res = admin_client.post(
        f"/api/v1/catalog/admin/products/{prod_id}/variants/",
        {
            "sku": "KB-PRO-RED",
            "attribute_value_ids": [val_id],
            "base_price": "94.99",
        },
        format="json",
    )
    assert var_res.status_code == status.HTTP_201_CREATED
    var_id = var_res.json()["data"]["id"]

    # 2. Admin restocks inventory
    restock_res = admin_client.post(
        f"/api/v1/inventory/admin/{var_id}/increase/",
        {"quantity": 100, "reason": "Restocked bulk pallet"},
        format="json",
    )
    assert restock_res.status_code == status.HTTP_200_OK
    assert restock_res.json()["data"]["quantity"] == 100

    # 3. Customer places COD Order
    cust_client = APIClient()
    cust_client.force_authenticate(user=customer_user)
    cust_client.post(
        "/api/v1/cart/items/",
        {"product_id": prod_id, "variant_id": var_id, "quantity": 1},
        format="json",
    )
    checkout_res = cust_client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": customer_user.email,
            "shipping_address": {
                "full_name": "Alice Customer",
                "phone_number": "+16175551234",
                "street_address_1": "123 Main St",
                "city": "Boston",
                "state_or_province": "MA",
                "postal_code": "02108",
                "country": "United States",
            },
            "delivery_option": DeliveryOption.STANDARD,
            "payment_method": PaymentMethod.CASH_ON_DELIVERY,
        },
        format="json",
    )
    assert checkout_res.status_code == status.HTTP_201_CREATED
    order_id = checkout_res.json()["data"]["id"]

    # 4. Initialize COD payment tracking
    init_cod_res = cust_client.post(
        "/api/v1/payments/initialize/",
        {"order_id": order_id, "provider": PaymentProviderName.CASH_ON_DELIVERY},
        format="json",
    )
    assert init_cod_res.status_code == status.HTTP_200_OK
    cod_ref = init_cod_res.json()["data"]["reference"]

    # 5. Admin advances order transitions
    pay_conf_res = admin_client.post(
        f"/api/v1/orders/admin/{order_id}/transition/",
        {"to_status": OrderStatus.PAYMENT_CONFIRMED, "reason": "Order verified by admin"},
        format="json",
    )
    assert pay_conf_res.status_code == status.HTTP_200_OK

    trans_res = admin_client.post(
        f"/api/v1/orders/admin/{order_id}/transition/",
        {"to_status": OrderStatus.PROCESSING, "reason": "Warehouse packing order"},
        format="json",
    )
    assert trans_res.status_code == status.HTTP_200_OK
    assert trans_res.json()["data"]["status"] == OrderStatus.PROCESSING

    # 6. Admin creates shipment
    ship_res = admin_client.post(
        "/api/v1/delivery/admin/shipments/create/",
        {
            "order_id": order_id,
            "carrier": DeliveryCarrier.MANUAL,
            "notes": "Handing off to courier.",
        },
        format="json",
    )
    assert ship_res.status_code == status.HTTP_201_CREATED
    shipment_id = ship_res.json()["data"]["id"]

    # 7. Admin updates delivery status to IN_TRANSIT then DELIVERED
    in_transit_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {
            "status": ShipmentStatus.IN_TRANSIT,
            "description": "Departed warehouse with dispatch driver",
        },
        format="json",
    )
    assert in_transit_res.status_code == status.HTTP_200_OK

    delivered_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {"status": ShipmentStatus.DELIVERED, "description": "Delivered and paid in cash"},
        format="json",
    )
    assert delivered_res.status_code == status.HTTP_200_OK

    # 8. Admin confirms COD Payment collection
    confirm_cod_res = admin_client.post(
        "/api/v1/payments/admin/cod/confirm/",
        {"reference": cod_ref, "notes": "Cash collected upon delivery by courier"},
        format="json",
    )
    assert confirm_cod_res.status_code == status.HTTP_200_OK
    assert confirm_cod_res.json()["data"]["status"] == PaymentStatus.SUCCEEDED

    # 8. Customer submits refund request -> Admin reviews and rejects with documented notes
    refund_res = cust_client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": order_id,
            "requested_amount": "50.00",
            "reason": RefundReason.OTHER,
            "description": "Requesting courtesy discount after delivery.",
        },
        format="json",
    )
    assert refund_res.status_code == status.HTTP_201_CREATED
    refund_id = refund_res.json()["data"]["id"]

    # Admin rejects refund
    reject_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/reject/",
        {
            "rejection_reason": "Post-delivery courtesy discounts are not covered under warranty.",
            "admin_notes": "Explained store policy via support chat.",
        },
        format="json",
    )
    assert reject_res.status_code == status.HTTP_200_OK
    assert reject_res.json()["data"]["status"] == RefundStatus.REJECTED

    # 9. Admin reviews and resolves support ticket
    ticket = SupportTicket.objects.create(
        ticket_number="TKT-2026-9999",
        customer=customer_user,
        customer_email=customer_user.email,
        subject="General Store Inquiry",
        description="Customer asking about return shipping labels.",
        status=TicketStatus.OPEN,
    )
    ticket_update_res = admin_client.patch(
        f"/api/v1/chatbot/admin/tickets/{ticket.id}/",
        {
            "status": TicketStatus.RESOLVED,
            "resolution_notes": "Provided digital return label instructions to customer.",
        },
        format="json",
    )
    assert ticket_update_res.status_code == status.HTTP_200_OK
    assert ticket_update_res.json()["ticket"]["status"] == TicketStatus.RESOLVED
