import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions


@pytest.mark.django_db
def test_public_store_config_api():
    client = APIClient()
    response = client.get("/api/v1/store/config/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True
    assert "store" in data["data"]
    assert "branding" in data["data"]
    assert "features" in data["data"]
    assert data["data"]["features"]["stripe_enabled"] is True


@pytest.mark.django_db
def test_admin_store_config_unauthorized():
    client = APIClient()
    response = client.get("/api/v1/store/admin/config/")
    assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]


@pytest.mark.django_db
def test_admin_store_config_customer_forbidden():
    sync_default_roles_and_permissions()
    customer, tokens, _ = register_user(
        email="customerconfig@example.com",
        password="SecurePassword123!",
    )
    assign_role_to_user(user=customer, role_code=RoleCode.CUSTOMER)

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    response = client.get("/api/v1/store/admin/config/")
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_admin_store_config_update_by_superadmin():
    sync_default_roles_and_permissions()
    superadmin = User.objects.create_superuser(
        email="storeadminuser@example.com",
        password="SuperPassword123!",
    )

    client = APIClient()
    client.force_authenticate(user=superadmin)

    # 1. GET full config
    get_res = client.get("/api/v1/store/admin/config/")
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["data"]["name"] is not None

    # 2. PATCH config
    patch_res = client.patch(
        "/api/v1/store/admin/config/",
        {
            "name": "Luxury Silk Apparel",
            "primary_color": "#111827",
            "paystack_enabled": True,
            "chatbot_enabled": False,
        },
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    data = patch_res.json()["data"]
    assert data["name"] == "Luxury Silk Apparel"
    assert data["branding"]["primary_color"] == "#111827"
    assert data["settings"]["paystack_enabled"] is True
    assert data["settings"]["chatbot_enabled"] is False

    # 3. Verify public config reflected updates
    pub_res = client.get("/api/v1/store/config/")
    pub_data = pub_res.json()["data"]
    assert pub_data["store"]["name"] == "Luxury Silk Apparel"
    assert pub_data["branding"]["primary_color"] == "#111827"
    assert pub_data["features"]["paystack_enabled"] is True
