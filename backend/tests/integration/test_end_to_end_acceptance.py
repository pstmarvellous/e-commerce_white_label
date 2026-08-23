from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.catalog.models import ProductVariant
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.models import Order


@pytest.mark.django_db
def test_full_customer_and_admin_end_to_end_lifecycle():
    """Complete E2E acceptance test simulating Customer, Admin, and Delivery flows."""
    sync_default_roles_and_permissions()
    client = APIClient()

    # 1. SETUP STORE ADMIN
    admin_user = User.objects.create_user(
        email="admin@commerceforge.com",
        password="AdminPassword123!",
        first_name="Admin",
        last_name="User",
        is_staff=True,
    )
    assign_role_to_user(user=admin_user, role_code=RoleCode.STORE_ADMIN)

    # 2. ADMIN: Create Category, Attribute, Product, Variants, Stock
    client.force_authenticate(user=admin_user)
    cat_res = client.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Footwear", "description": "Premium athletic shoes"},
        format="json",
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.data["data"]["id"]

    attr_res = client.post(
        "/api/v1/catalog/admin/attributes/",
        {"name": "Shoe Size", "code": "shoe_size", "attribute_type": "TEXT"},
        format="json",
    )
    assert attr_res.status_code == 201
    attr_id = attr_res.data["data"]["id"]

    val_res = client.post(
        f"/api/v1/catalog/admin/attributes/{attr_id}/values/",
        {"value": "US 10.5", "display_value": "10.5"},
        format="json",
    )
    assert val_res.status_code == 201
    val_id = val_res.data["data"]["id"]

    prod_res = client.post(
        "/api/v1/catalog/admin/products/",
        {
            "name": "Velocity Running Shoes",
            "sku": "VEL-RUN-01",
            "base_price": "150.00",
            "category_id": cat_id,
            "description": "High performance sneakers",
            "status": "ACTIVE",
        },
        format="json",
    )
    assert prod_res.status_code == 201
    prod_id = prod_res.data["data"]["id"]

    var_res = client.post(
        f"/api/v1/catalog/admin/products/{prod_id}/variants/",
        {
            "sku": "VEL-RUN-01-105",
            "base_price": "150.00",
            "attribute_value_ids": [val_id],
        },
        format="json",
    )
    assert var_res.status_code == 201
    var_id = var_res.data["data"]["id"]

    # Stock the variant with 5 units
    var = ProductVariant.objects.get(id=var_id)
    inv = get_or_create_inventory(variant=var, quantity=5)

    # 3. CUSTOMER JOURNEY: Browse -> Cart -> Checkout -> Payment
    client.force_authenticate(user=None)  # Guest customer

    # Public catalog check
    browse_res = client.get("/api/v1/catalog/products/")
    assert browse_res.status_code == 200
    assert browse_res.data["data"]["count"] >= 1

    # Add to cart
    cart_init = client.get("/api/v1/cart/")
    assert cart_init.status_code == 200
    cart_data = cart_init.data["data"]
    guest_token = cart_data["guest_token"]
    client.credentials(HTTP_X_GUEST_CART_TOKEN=str(guest_token))

    add_cart = client.post(
        "/api/v1/cart/items/",
        {"product_id": prod_id, "variant_id": var_id, "quantity": 2},
        format="json",
    )
    assert add_cart.status_code == 200
    assert add_cart.data["data"]["total_quantity"] == 2

    # Customer registration & login
    reg_res = client.post(
        "/api/v1/accounts/register/",
        {
            "email": "buyer@example.com",
            "password": "SecurePassword123!",
            "first_name": "John",
            "last_name": "Buyer",
        },
        format="json",
    )
    assert reg_res.status_code == 201

    login_res = client.post(
        "/api/v1/accounts/login/",
        {"email": "buyer@example.com", "password": "SecurePassword123!"},
        format="json",
    )
    assert login_res.status_code == 200
    login_data = login_res.data.get("data") or login_res.data
    buyer_token = login_data["tokens"]["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")

    # Checkout
    checkout_res = client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": "buyer@example.com",
            "guest_token": str(guest_token),
            "delivery_option": "STANDARD",
            "shipping_address": {
                "full_name": "John Buyer",
                "phone_number": "+15550199",
                "street_address_1": "100 Market St",
                "city": "Boston",
                "state_or_province": "MA",
                "postal_code": "02108",
                "country": "US",
            },
        },
        format="json",
    )
    assert checkout_res.status_code == 201
    order_id = checkout_res.data["data"]["id"]

    # Verify inventory was reserved (5 on-hand - 2 reserved = 3 available)
    inv.refresh_from_db()
    assert inv.reserved_quantity == 2
    assert inv.available_quantity == 3

    # Initialize & verify payment (Stripe simulation)
    pay_init = client.post(
        "/api/v1/payments/initialize/",
        {"order_id": order_id, "provider": "STRIPE"},
        format="json",
    )
    assert pay_init.status_code == 200
    payment_ref = pay_init.data["data"]["reference"]

    pay_verify = client.post(
        "/api/v1/payments/verify/",
        {"reference": payment_ref, "provider": "STRIPE"},
        format="json",
    )
    assert pay_verify.status_code == 200
    assert pay_verify.data["data"]["status"] == "SUCCEEDED"

    # Confirm order state updated to PAYMENT_CONFIRMED
    order = Order.objects.get(id=order_id)
    assert order.status == OrderStatus.PAYMENT_CONFIRMED

    # Inventory committed (3 on hand, 0 reserved)
    inv.refresh_from_db()
    assert inv.quantity == 3
    assert inv.reserved_quantity == 0

    # 4. ADMIN FULFILLMENT & SHIPMENT
    client.force_authenticate(user=admin_user)

    # Transition order to PROCESSING
    trans_res = client.post(
        f"/api/v1/orders/admin/{order_id}/transition/",
        {"to_status": "PROCESSING", "reason": "Order packed and verified"},
        format="json",
    )
    assert trans_res.status_code == 200

    # Create shipment
    ship_res = client.post(
        "/api/v1/deliveries/admin/shipments/",
        {
            "order_id": order_id,
            "carrier": "FEDEX",
            "service_level": "EXPRESS_SAVER",
            "notes": "Fragile items",
        },
        format="json",
    )
    assert ship_res.status_code == 201
    ship_data = ship_res.data.get("data") or ship_res.data.get("shipment")
    shipment_id = ship_data["id"]
    tracking_number = ship_data["tracking_number"]

    # Add transit checkpoint
    ckpt_res = client.post(
        f"/api/v1/deliveries/admin/shipments/{shipment_id}/event/",
        {
            "status": "IN_TRANSIT",
            "location": "Distribution Hub - Newark, NJ",
            "description": "Scanned into transit sorting system",
        },
        format="json",
    )
    assert ckpt_res.status_code in (200, 201)

    # 5. PUBLIC SHIPMENT TRACKING
    client.force_authenticate(user=None)
    track_res = client.get(f"/api/v1/deliveries/tracking/{tracking_number}/")
    assert track_res.status_code == 200
    assert track_res.data["data"]["tracking_number"] == tracking_number
    assert len(track_res.data["data"]["events"]) >= 1

    # 6. RETURN & REFUND FLOW
    # Mark shipment DELIVERED
    client.force_authenticate(user=admin_user)
    client.post(
        f"/api/v1/deliveries/admin/shipments/{shipment_id}/event/",
        {"status": "DELIVERED", "location": "Boston, MA", "description": "Delivered to recipient"},
        format="json",
    )

    # Customer requests refund
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {buyer_token}")
    buyer_user = User.objects.get(email="buyer@example.com")
    client.force_authenticate(user=buyer_user)

    refund_req = client.post(
        "/api/v1/refunds/customer/requests/",
        {
            "order_id": order_id,
            "requested_amount": "150.00",
            "reason": "OTHER",
            "description": "Slight size variance, requesting return",
        },
        format="json",
    )
    assert refund_req.status_code == 201
    refund_data = refund_req.data.get("data") or refund_req.data.get("refund_request")
    refund_id = refund_data["id"]

    # Admin approves refund
    client.force_authenticate(user=admin_user)
    appr_res = client.post(f"/api/v1/refunds/admin/requests/{refund_id}/approve/", format="json")
    assert appr_res.status_code == 200
    assert appr_res.data["data"]["status"] in ("APPROVED", "COMPLETED")


@pytest.mark.django_db
def test_inventory_concurrency_and_overselling_protection():
    """Verify inventory locking prevents overselling under constrained stock."""
    sync_default_roles_and_permissions()

    # Product with only 1 unit in stock
    cat = create_category(name="Exclusive", slug="exclusive")
    attr = create_attribute(name="Color", code="color")
    val = create_attribute_value(attribute=attr, value="Black")
    prod = create_product(
        name="Limited Item",
        sku="LIM-01",
        base_price=Decimal("100.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    var = create_product_variant(
        product=prod,
        sku="LIM-01-V",
        base_price=Decimal("100.00"),
        attribute_value_ids=[str(val.id)],
    )
    inv = get_or_create_inventory(variant=var, quantity=1)

    # Buyer A creates cart and checks out 1 unit
    client_a = APIClient()
    cart_a_res = client_a.get("/api/v1/cart/")
    sess_a = cart_a_res.data["data"]["guest_token"]
    client_a.credentials(HTTP_X_GUEST_CART_TOKEN=str(sess_a))
    add_a = client_a.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var.id), "quantity": 1},
        format="json",
    )
    assert add_a.status_code == 200

    checkout_a = client_a.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": "buyer_a@example.com",
            "guest_token": str(sess_a),
            "delivery_option": "STANDARD",
            "shipping_address": {
                "full_name": "Buyer A",
                "phone_number": "+12345",
                "street_address_1": "1 Road",
                "city": "Boston",
                "state_or_province": "MA",
                "postal_code": "02108",
                "country": "US",
            },
        },
        format="json",
    )
    assert checkout_a.status_code == 201

    # Buyer B attempts to add the same item to cart (now 0 available)
    client_b = APIClient()
    cart_b_res = client_b.get("/api/v1/cart/")
    sess_b = cart_b_res.data["data"]["guest_token"]
    client_b.credentials(HTTP_X_GUEST_CART_TOKEN=str(sess_b))
    add_b = client_b.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var.id), "quantity": 1},
        format="json",
    )
    assert add_b.status_code == 400
    assert "stock" in str(add_b.data).lower() or "insufficient" in str(add_b.data).lower()

    # Cancel Buyer A's order -> Stock is released back to available inventory
    order_a_id = checkout_a.data["data"]["id"]
    from apps.orders.services import cancel_order

    cancel_order(order_or_id=order_a_id, reason="Customer cancelled before payment")

    inv.refresh_from_db()
    assert inv.available_quantity == 1

    # Buyer B can now add to cart and checkout successfully
    add_b_retry = client_b.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var.id), "quantity": 1},
        format="json",
    )
    assert add_b_retry.status_code == 200

    checkout_b_retry = client_b.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": "buyer_b@example.com",
            "guest_token": str(sess_b),
            "delivery_option": "STANDARD",
            "shipping_address": {
                "full_name": "Buyer B",
                "phone_number": "+12345",
                "street_address_1": "2 Road",
                "city": "Boston",
                "state_or_province": "MA",
                "postal_code": "02108",
                "country": "US",
            },
        },
        format="json",
    )
    assert checkout_b_retry.status_code == 201


@pytest.mark.django_db
def test_staff_role_permission_isolation():
    """Verify granular RBAC permissions for staff vs admins."""
    sync_default_roles_and_permissions()
    client = APIClient()

    staff_user = User.objects.create_user(
        email="customer_care_staff@commerceforge.com",
        password="StaffPassword123!",
        first_name="Care",
        last_name="Staff",
        is_staff=True,
    )
    assign_role_to_user(user=staff_user, role_code=RoleCode.CUSTOMER_CARE)

    client.force_authenticate(user=staff_user)

    # Customer care CAN view orders
    orders_res = client.get("/api/v1/orders/admin/")
    assert orders_res.status_code == 200

    # Customer care CANNOT create products (forbidden 403)
    prod_res = client.post(
        "/api/v1/catalog/admin/products/",
        {"name": "Unauthorized Product", "sku": "UNAUTH-01", "base_price": "100.00"},
        format="json",
    )
    assert prod_res.status_code == 403
