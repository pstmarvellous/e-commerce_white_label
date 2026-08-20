import uuid
from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.services import sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.services import get_or_create_inventory


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(
        email="customercart@example.com",
        password="CustomerCartPassword123!",
    )
    return user


@pytest.fixture
def cart_products(db):
    cat = create_category(name="Fashion")
    prod = create_product(
        name="Denim Jacket",
        sku="DJ-01",
        base_price=Decimal("80.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_m = create_attribute_value(attribute=attr, value="M")
    val_l = create_attribute_value(attribute=attr, value="L")

    var_m = create_product_variant(product=prod, sku="DJ-01-M", attribute_value_ids=[str(val_m.id)])
    var_l = create_product_variant(product=prod, sku="DJ-01-L", attribute_value_ids=[str(val_l.id)])

    get_or_create_inventory(variant=var_m, quantity=15)
    get_or_create_inventory(variant=var_l, quantity=5)

    return {"product": prod, "var_m": var_m, "var_l": var_l}


@pytest.mark.django_db
def test_guest_cart_api_workflow(cart_products):
    client = APIClient()
    guest_token = str(uuid.uuid4())
    headers = {"HTTP_X_GUEST_CART_TOKEN": guest_token}

    prod = cart_products["product"]
    var_m = cart_products["var_m"]

    # 1. Get empty guest cart
    res = client.get("/api/v1/cart/", **headers)
    assert res.status_code == status.HTTP_200_OK
    data = res.json()["data"]
    assert data["is_guest"] is True
    assert data["total_items_count"] == 0

    # 2. Add item to guest cart
    add_res = client.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var_m.id), "quantity": 2},
        format="json",
        **headers,
    )
    assert add_res.status_code == status.HTTP_200_OK
    cart_data = add_res.json()["data"]
    assert cart_data["total_quantity"] == 2
    assert cart_data["subtotal"] == "160.00"
    item_id = cart_data["items"][0]["id"]

    # 3. Update quantity
    patch_res = client.patch(
        f"/api/v1/cart/items/{item_id}/",
        {"quantity": 3},
        format="json",
        **headers,
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["data"]["total_quantity"] == 3

    # 4. Validate cart endpoint
    val_res = client.get("/api/v1/cart/validate/", **headers)
    assert val_res.status_code == status.HTTP_200_OK
    assert val_res.json()["data"]["is_valid"] is True

    # 5. Remove item
    del_res = client.delete(f"/api/v1/cart/items/{item_id}/", **headers)
    assert del_res.status_code == status.HTTP_200_OK
    assert del_res.json()["data"]["total_items_count"] == 0


@pytest.mark.django_db
def test_authenticated_cart_and_merge_api(customer_user, cart_products):
    client = APIClient()
    prod = cart_products["product"]
    var_m = cart_products["var_m"]
    var_l = cart_products["var_l"]

    # 1. Guest creates a cart and adds 1x var_m
    guest_token = str(uuid.uuid4())
    guest_headers = {"HTTP_X_GUEST_CART_TOKEN": guest_token}
    client.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var_m.id), "quantity": 1},
        format="json",
        **guest_headers,
    )

    # 2. Customer logs in and adds 1x var_l to their authenticated cart
    client.force_authenticate(user=customer_user)
    client.post(
        "/api/v1/cart/items/",
        {"product_id": str(prod.id), "variant_id": str(var_l.id), "quantity": 2},
        format="json",
    )

    # 3. Merge guest cart into user cart
    merge_res = client.post(
        "/api/v1/cart/merge/",
        {"guest_token": guest_token},
        format="json",
    )
    assert merge_res.status_code == status.HTTP_200_OK
    merged_data = merge_res.json()["data"]
    assert merged_data["is_guest"] is False
    assert merged_data["total_items_count"] == 2
    assert merged_data["total_quantity"] == 3
