import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user


@pytest.mark.django_db
def test_api_register_success():
    client = APIClient()
    payload = {
        "email": "apiregister@example.com",
        "password": "SecurePassword123!",
        "first_name": "John",
        "last_name": "Doe",
        "phone_number": "+1234567890",
    }
    response = client.post("/api/v1/auth/register/", payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["success"] is True
    assert data["data"]["user"]["email"] == "apiregister@example.com"
    assert "tokens" in data["data"]
    assert "verification_token" in data["data"]


@pytest.mark.django_db
def test_api_register_duplicate_email():
    client = APIClient()
    payload = {
        "email": "duplicateapi@example.com",
        "password": "SecurePassword123!",
    }
    client.post("/api/v1/auth/register/", payload, format="json")
    response = client.post("/api/v1/auth/register/", payload, format="json")
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "EMAIL_ALREADY_EXISTS"


@pytest.mark.django_db
def test_api_login_success():
    register_user(
        email="apilogin@example.com",
        password="SecurePassword123!",
    )
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/",
        {"email": "apilogin@example.com", "password": "SecurePassword123!"},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True
    assert "access" in data["data"]["tokens"]


@pytest.mark.django_db
def test_api_login_invalid_credentials():
    client = APIClient()
    response = client.post(
        "/api/v1/auth/login/",
        {"email": "nonexistent@example.com", "password": "WrongPassword!"},
        format="json",
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.django_db
def test_api_token_refresh_and_rotation():
    _, tokens, _ = register_user(
        email="refreshtest@example.com",
        password="SecurePassword123!",
    )
    client = APIClient()
    response = client.post(
        "/api/v1/auth/refresh/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["success"] is True
    assert "access" in data["data"]
    assert "refresh" in data["data"]


@pytest.mark.django_db
def test_api_logout_and_revocation():
    user, tokens, _ = register_user(
        email="logouttest@example.com",
        password="SecurePassword123!",
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    response = client.post(
        "/api/v1/auth/logout/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK

    # Reusing the revoked refresh token must fail
    refresh_response = client.post(
        "/api/v1/auth/refresh/",
        {"refresh": tokens["refresh"]},
        format="json",
    )
    assert refresh_response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_api_email_verification():
    user, _, verification_token = register_user(
        email="apiverify@example.com",
        password="SecurePassword123!",
    )
    client = APIClient()
    response = client.post(
        "/api/v1/auth/verify-email/",
        {"token": verification_token.token},
        format="json",
    )
    assert response.status_code == status.HTTP_200_OK
    user.refresh_from_db()
    assert user.is_verified is True


@pytest.mark.django_db
def test_api_password_reset_workflow():
    user, _, _ = register_user(
        email="apireset@example.com",
        password="OldPassword123!",
    )
    client = APIClient()
    # 1. Request reset
    req_res = client.post(
        "/api/v1/auth/password-reset/",
        {"email": "apireset@example.com"},
        format="json",
    )
    assert req_res.status_code == status.HTTP_200_OK

    reset_token = user.password_reset_tokens.first()
    assert reset_token is not None

    # 2. Confirm reset
    conf_res = client.post(
        "/api/v1/auth/password-reset-confirm/",
        {"token": reset_token.token, "new_password": "BrandNewPassword123!"},
        format="json",
    )
    assert conf_res.status_code == status.HTTP_200_OK

    # 3. Login with new password
    login_res = client.post(
        "/api/v1/auth/login/",
        {"email": "apireset@example.com", "password": "BrandNewPassword123!"},
        format="json",
    )
    assert login_res.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_api_profile_retrieval_and_update():
    user, tokens, _ = register_user(
        email="profileapi@example.com",
        password="SecurePassword123!",
        first_name="InitialFirst",
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    # GET profile
    get_res = client.get("/api/v1/auth/profile/")
    assert get_res.status_code == status.HTTP_200_OK
    assert get_res.json()["data"]["first_name"] == "InitialFirst"

    # PATCH profile
    patch_res = client.patch(
        "/api/v1/auth/profile/",
        {"first_name": "UpdatedFirst", "default_currency": "GBP"},
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    data = patch_res.json()["data"]
    assert data["first_name"] == "UpdatedFirst"
    assert data["profile"]["default_currency"] == "GBP"


@pytest.mark.django_db
def test_api_unauthorized_profile_access():
    client = APIClient()
    response = client.get("/api/v1/auth/profile/")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
