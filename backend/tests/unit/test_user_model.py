import pytest

from apps.accounts.models import User


@pytest.mark.django_db
def test_create_user_successful():
    user = User.objects.create_user(
        email="customer@example.com",
        password="SecurePassword123!",
        first_name="Jane",
        last_name="Doe",
    )
    assert user.email == "customer@example.com"
    assert user.first_name == "Jane"
    assert user.is_active is True
    assert user.is_staff is False
    assert user.check_password("SecurePassword123!") is True


@pytest.mark.django_db
def test_create_superuser_successful():
    admin = User.objects.create_superuser(
        email="admin@example.com",
        password="SuperAdminPassword123!",
    )
    assert admin.email == "admin@example.com"
    assert admin.is_staff is True
    assert admin.is_superuser is True
    assert admin.is_verified is True
