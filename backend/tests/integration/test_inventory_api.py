from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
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
def inventory_manager_user(auth_roles):
    user, _, _ = register_user(
        email="invmanager@example.com",
        password="InvManagerPassword123!",
    )
    assign_role_to_user(user=user, role_code=RoleCode.INVENTORY_MANAGER)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(
        email="customerinv@example.com",
        password="CustomerPassword123!",
    )
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def inventory_test_setup(db):
    cat = create_category(name="Apparel")
    prod = create_product(
        name="Hoodie",
        sku="HD-10",
        base_price=Decimal("50.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_m = create_attribute_value(attribute=attr, value="M")
    val_l = create_attribute_value(attribute=attr, value="L")

    var_m = create_product_variant(product=prod, sku="HD-10-M", attribute_value_ids=[str(val_m.id)])
    var_l = create_product_variant(product=prod, sku="HD-10-L", attribute_value_ids=[str(val_l.id)])

    inv_m = get_or_create_inventory(variant=var_m, quantity=25, low_stock_threshold=5)
    inv_l = get_or_create_inventory(variant=var_l, quantity=3, low_stock_threshold=5)

    return {"product": prod, "var_m": var_m, "var_l": var_l, "inv_m": inv_m, "inv_l": inv_l}


@pytest.mark.django_db
def test_admin_inventory_list_and_filters(inventory_manager_user, inventory_test_setup):
    client = APIClient()
    client.force_authenticate(user=inventory_manager_user)

    # 1. Full inventory list
    res = client.get("/api/v1/inventory/admin/")
    assert res.status_code == status.HTTP_200_OK
    data = res.json()["data"]
    assert data["count"] == 2

    # 2. Filter low stock only
    low_res = client.get("/api/v1/inventory/admin/low-stock/")
    assert low_res.status_code == status.HTTP_200_OK
    assert low_res.json()["data"]["count"] == 1
    assert low_res.json()["data"]["results"][0]["variant_sku"] == "HD-10-L"

    # 3. Search query
    search_res = client.get("/api/v1/inventory/admin/?search=HD-10-M")
    assert search_res.json()["data"]["count"] == 1
    assert search_res.json()["data"]["results"][0]["variant_sku"] == "HD-10-M"


@pytest.mark.django_db
def test_admin_inventory_mutations_and_audit(inventory_manager_user, inventory_test_setup):
    var_m = inventory_test_setup["var_m"]
    client = APIClient()
    client.force_authenticate(user=inventory_manager_user)

    # 1. Retrieve variant inventory detail
    detail_res = client.get(f"/api/v1/inventory/admin/{var_m.id}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.json()["data"]["quantity"] == 25

    # 2. Increase stock
    inc_res = client.post(
        f"/api/v1/inventory/admin/{var_m.id}/increase/",
        {"quantity": 10, "reason": "Restocked"},
        format="json",
    )
    assert inc_res.status_code == status.HTTP_200_OK
    assert inc_res.json()["data"]["quantity"] == 35

    # 3. Decrease stock
    dec_res = client.post(
        f"/api/v1/inventory/admin/{var_m.id}/decrease/",
        {"quantity": 5, "reason": "Damaged items write-off"},
        format="json",
    )
    assert dec_res.status_code == status.HTTP_200_OK
    assert dec_res.json()["data"]["quantity"] == 30

    # 4. Manual Adjustment
    adj_res = client.post(
        f"/api/v1/inventory/admin/{var_m.id}/adjust/",
        {"new_quantity": 40, "low_stock_threshold": 8, "reason": "Audited count"},
        format="json",
    )
    assert adj_res.status_code == status.HTTP_200_OK
    assert adj_res.json()["data"]["quantity"] == 40
    assert adj_res.json()["data"]["low_stock_threshold"] == 8

    # 5. Audit logs endpoint
    logs_res = client.get(f"/api/v1/inventory/admin/{var_m.id}/logs/")
    assert logs_res.status_code == status.HTTP_200_OK
    logs_data = logs_res.json()["data"]["results"]
    assert len(logs_data) >= 4  # initial + increase + decrease + adjustment
    assert logs_data[0]["change_type"] == "ADJUSTMENT"


@pytest.mark.django_db
def test_admin_inventory_authorization(customer_user, inventory_test_setup):
    var_m = inventory_test_setup["var_m"]
    client = APIClient()

    # 1. Unauthenticated request is rejected
    unauth_res = client.get("/api/v1/inventory/admin/")
    assert unauth_res.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # 2. Customer role is forbidden
    client.force_authenticate(user=customer_user)
    cust_res = client.get("/api/v1/inventory/admin/")
    assert cust_res.status_code == status.HTTP_403_FORBIDDEN

    # Customer cannot adjust stock
    cust_adj = client.post(f"/api/v1/inventory/admin/{var_m.id}/adjust/", {"new_quantity": 100})
    assert cust_adj.status_code == status.HTTP_403_FORBIDDEN
