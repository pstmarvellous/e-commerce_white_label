from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.catalog.constants import ProductStatus
from apps.catalog.services import create_category, create_product
from apps.recommendations.constants import RecommendationContext
from apps.recommendations.services import record_product_view


@pytest.fixture
def api_catalog_setup(db):
    user, _, _ = register_user(email="rec_api_user@example.com", password="RecUserPass123!")

    cat = create_category(name="Gadgets")
    p1 = create_product(
        name="Smart Watch",
        sku="SW-01",
        base_price=Decimal("199.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    p2 = create_product(
        name="Fitness Band",
        sku="FB-02",
        base_price=Decimal("79.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    p3 = create_product(
        name="Smart Ring",
        sku="SR-03",
        base_price=Decimal("149.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )

    return {"user": user, "cat": cat, "p1": p1, "p2": p2, "p3": p3}


@pytest.mark.django_db
def test_track_product_view_api(api_catalog_setup):
    p1 = api_catalog_setup["p1"]
    client = APIClient()

    # Guest view tracking
    res = client.post(
        "/api/v1/recommendations/views/track/",
        {"product_id": str(p1.id), "session_id": "guest_abc_123"},
        format="json",
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["success"] is True


@pytest.mark.django_db
def test_context_recommendations_home_page_api(api_catalog_setup):
    user = api_catalog_setup["user"]
    p1 = api_catalog_setup["p1"]
    p2 = api_catalog_setup["p2"]

    record_product_view(product_or_id=p1, user=user)
    record_product_view(product_or_id=p2, user=user)

    client = APIClient()
    client.force_authenticate(user=user)

    res = client.get(f"/api/v1/recommendations/?context={RecommendationContext.HOME_PAGE}")
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["success"] is True
    assert res.json()["context"] == RecommendationContext.HOME_PAGE
    assert len(res.json()["sections"]) >= 1


@pytest.mark.django_db
def test_context_recommendations_product_page_api(api_catalog_setup):
    p1 = api_catalog_setup["p1"]
    client = APIClient()

    res = client.get(
        f"/api/v1/recommendations/?context={RecommendationContext.PRODUCT_PAGE}&product_id={p1.id}"
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["success"] is True
    assert res.json()["context"] == RecommendationContext.PRODUCT_PAGE
    assert len(res.json()["sections"]) >= 1


@pytest.mark.django_db
def test_direct_strategy_endpoints(api_catalog_setup):
    user = api_catalog_setup["user"]
    p1 = api_catalog_setup["p1"]

    record_product_view(product_or_id=p1, user=user)

    client = APIClient()
    client.force_authenticate(user=user)

    # 1. Similar products
    sim_res = client.get(f"/api/v1/recommendations/similar/{p1.id}/")
    assert sim_res.status_code == status.HTTP_200_OK
    assert "products" in sim_res.json()

    # 2. Popular products
    pop_res = client.get("/api/v1/recommendations/popular/")
    assert pop_res.status_code == status.HTTP_200_OK
    assert "products" in pop_res.json()

    # 3. Recently viewed
    rec_res = client.get("/api/v1/recommendations/recently-viewed/")
    assert rec_res.status_code == status.HTTP_200_OK
    assert len(rec_res.json()["products"]) >= 1
