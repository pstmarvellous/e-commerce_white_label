from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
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


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def superadmin_user(auth_roles):
    return User.objects.create_superuser(
        email="catalogadmin@example.com",
        password="SuperAdminPassword123!",
    )


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(
        email="storeadmin@example.com",
        password="StoreAdminPassword123!",
    )
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(
        email="customer@example.com",
        password="CustomerPassword123!",
    )
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.mark.django_db
def test_public_category_endpoints():
    cat = create_category(name="Outerwear", description="Jackets & Coats")
    create_category(name="Leather Jackets", parent_category_id=str(cat.id))

    client = APIClient()

    # List tree
    res = client.get("/api/v1/catalog/categories/")
    assert res.status_code == status.HTTP_200_OK
    data = res.json()["data"]
    assert len(data) == 1
    assert data[0]["name"] == "Outerwear"
    assert len(data[0]["children"]) == 1
    assert data[0]["children"][0]["name"] == "Leather Jackets"

    # Detail by slug
    detail_res = client.get("/api/v1/catalog/categories/outerwear/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.json()["data"]["name"] == "Outerwear"


@pytest.mark.django_db
def test_public_product_listing_and_filtering():
    cat1 = create_category(name="Men")
    cat2 = create_category(name="Women")

    create_product(
        name="Linen Shirt",
        sku="LIN-001",
        base_price=Decimal("45.00"),
        brand="SummerLine",
        category_id=str(cat1.id),
        status=ProductStatus.ACTIVE,
        is_featured=True,
    )
    create_product(
        name="Denim Jeans",
        sku="DNM-001",
        base_price=Decimal("70.00"),
        brand="UrbanWear",
        category_id=str(cat1.id),
        status=ProductStatus.ACTIVE,
    )
    create_product(
        name="Silk Scarf",
        sku="SLK-001",
        base_price=Decimal("30.00"),
        brand="SummerLine",
        category_id=str(cat2.id),
        status=ProductStatus.ACTIVE,
    )
    # Draft product must not appear
    create_product(
        name="Secret Project",
        sku="SEC-001",
        base_price=Decimal("100.00"),
        status=ProductStatus.DRAFT,
    )

    client = APIClient()

    # 1. Full active listing
    res = client.get("/api/v1/catalog/products/")
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["data"]["count"] == 3

    # 2. Filter by category slug
    cat_res = client.get("/api/v1/catalog/products/?category=men")
    assert cat_res.json()["data"]["count"] == 2

    # 3. Filter by brand
    brand_res = client.get("/api/v1/catalog/products/?brand=SummerLine")
    assert brand_res.json()["data"]["count"] == 2

    # 4. Search query
    search_res = client.get("/api/v1/catalog/products/?search=Denim")
    assert search_res.json()["data"]["count"] == 1
    assert search_res.json()["data"]["results"][0]["sku"] == "DNM-001"

    # 5. Price filtering
    price_res = client.get("/api/v1/catalog/products/?min_price=40&max_price=60")
    assert price_res.json()["data"]["count"] == 1
    assert price_res.json()["data"]["results"][0]["sku"] == "LIN-001"

    # 6. Sorting
    sort_res = client.get("/api/v1/catalog/products/?sort_by=price_asc")
    skus = [r["sku"] for r in sort_res.json()["data"]["results"]]
    assert skus == ["SLK-001", "LIN-001", "DNM-001"]

    # 7. Featured endpoint
    feat_res = client.get("/api/v1/catalog/products/featured/")
    assert feat_res.status_code == status.HTTP_200_OK
    assert len(feat_res.json()["data"]) == 1
    assert feat_res.json()["data"][0]["sku"] == "LIN-001"


@pytest.mark.django_db
def test_public_product_detail_with_variants():
    cat = create_category(name="Laptops")
    prod = create_product(
        name="UltraBook Pro 14",
        sku="UB-14",
        base_price=Decimal("1200.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )

    attr_ram = create_attribute(name="RAM", code="ram")
    val_16 = create_attribute_value(attribute=attr_ram, value="16GB")
    val_32 = create_attribute_value(attribute=attr_ram, value="32GB")

    attr_storage = create_attribute(name="Storage", code="storage")
    val_512 = create_attribute_value(attribute=attr_storage, value="512GB")
    val_1tb = create_attribute_value(attribute=attr_storage, value="1TB")

    create_product_variant(
        product=prod,
        sku="UB-14-16-512",
        name="16GB / 512GB",
        attribute_value_ids=[str(val_16.id), str(val_512.id)],
    )
    create_product_variant(
        product=prod,
        sku="UB-14-32-1TB",
        name="32GB / 1TB",
        attribute_value_ids=[str(val_32.id), str(val_1tb.id)],
        base_price=Decimal("1600.00"),
    )

    client = APIClient()
    res = client.get("/api/v1/catalog/products/ultrabook-pro-14/")
    assert res.status_code == status.HTTP_200_OK
    data = res.json()["data"]
    assert data["name"] == "UltraBook Pro 14"
    assert len(data["variants"]) == 2
    assert data["variants"][0]["sku"] == "UB-14-16-512"
    assert len(data["variants"][0]["attributes"]) == 2


@pytest.mark.django_db
def test_admin_product_and_variant_crud(store_admin_user):
    client = APIClient()
    client.force_authenticate(user=store_admin_user)

    # 1. Create Category
    cat_res = client.post(
        "/api/v1/catalog/admin/categories/",
        {"name": "Smartwatches", "description": "Wearable tech"},
        format="multipart",
    )
    assert cat_res.status_code == status.HTTP_201_CREATED
    cat_id = cat_res.json()["data"]["id"]

    # 2. Create Attributes & Values
    attr_res = client.post(
        "/api/v1/catalog/admin/attributes/",
        {"name": "Band Color", "code": "band-color"},
        format="json",
    )
    assert attr_res.status_code == status.HTTP_201_CREATED
    attr_id = attr_res.json()["data"]["id"]

    val_res = client.post(
        f"/api/v1/catalog/admin/attributes/{attr_id}/values/",
        {"value": "Midnight Blue", "display_value": "#191970"},
        format="json",
    )
    assert val_res.status_code == status.HTTP_201_CREATED
    val_id = val_res.json()["data"]["id"]

    # 3. Create Product
    prod_res = client.post(
        "/api/v1/catalog/admin/products/",
        {
            "name": "Watch Series 9",
            "sku": "WCH-09",
            "base_price": "399.00",
            "category_id": cat_id,
            "status": "ACTIVE",
            "is_featured": True,
        },
        format="json",
    )
    assert prod_res.status_code == status.HTTP_201_CREATED
    prod_id = prod_res.json()["data"]["id"]

    # 4. Create Variant
    var_res = client.post(
        f"/api/v1/catalog/admin/products/{prod_id}/variants/",
        {
            "sku": "WCH-09-BLU",
            "attribute_value_ids": [val_id],
            "base_price": "429.00",
        },
        format="json",
    )
    assert var_res.status_code == status.HTTP_201_CREATED
    var_id = var_res.json()["data"]["id"]
    assert var_res.json()["data"]["effective_price"] == "429.00"

    # Verify variant admin detail
    var_detail = client.get(f"/api/v1/catalog/admin/products/{prod_id}/variants/{var_id}/")
    assert var_detail.status_code == status.HTTP_200_OK
    assert var_detail.json()["data"]["sku"] == "WCH-09-BLU"

    # 5. Duplicate variant check via API
    dup_res = client.post(
        f"/api/v1/catalog/admin/products/{prod_id}/variants/",
        {
            "sku": "WCH-09-BLU-2",
            "attribute_value_ids": [val_id],
        },
        format="json",
    )
    assert dup_res.status_code == status.HTTP_400_BAD_REQUEST
    assert dup_res.json()["error"]["code"] == "DUPLICATE_VARIANT_COMBINATION"

    # 6. Upload Image
    dummy_image = SimpleUploadedFile(
        name="watch.gif",
        content=b"GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;",
        content_type="image/gif",
    )
    img_res = client.post(
        f"/api/v1/catalog/admin/products/{prod_id}/images/",
        {"image": dummy_image, "alt_text": "Front view", "is_primary": True},
        format="multipart",
    )
    assert img_res.status_code == status.HTTP_201_CREATED
    assert img_res.json()["data"]["is_primary"] is True

    # 7. Update Product
    update_res = client.patch(
        f"/api/v1/catalog/admin/products/{prod_id}/",
        {"name": "Watch Series 9 Pro", "sale_price": "349.00"},
        format="json",
    )
    assert update_res.status_code == status.HTTP_200_OK
    assert update_res.json()["data"]["name"] == "Watch Series 9 Pro"
    assert update_res.json()["data"]["effective_price"] == "349.00"

    # 8. Archive Product
    del_res = client.delete(f"/api/v1/catalog/admin/products/{prod_id}/")
    assert del_res.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_admin_catalog_authorization(customer_user):
    client = APIClient()

    # 1. Unauthenticated cannot create category or product
    unauth_res = client.post("/api/v1/catalog/admin/products/", {"name": "Test"})
    assert unauth_res.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # 2. Customer user cannot access admin endpoints
    client.force_authenticate(user=customer_user)
    cust_res = client.post("/api/v1/catalog/admin/products/", {"name": "Test"})
    assert cust_res.status_code == status.HTTP_403_FORBIDDEN
