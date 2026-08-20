import pytest

from apps.accounts.exceptions import (
    AccountInactiveError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidOrExpiredTokenError,
    PasswordValidationError,
)
from apps.accounts.services import (
    authenticate_user,
    confirm_password_reset,
    register_user,
    request_password_reset,
    update_user_profile,
    verify_email,
)


@pytest.mark.django_db
def test_register_user_service():
    user, tokens, verification_token = register_user(
        email="newuser@example.com",
        password="SecurePassword123!",
        first_name="Alice",
        last_name="Smith",
    )
    assert user.email == "newuser@example.com"
    assert user.first_name == "Alice"
    assert user.is_verified is False
    assert "access" in tokens
    assert "refresh" in tokens
    assert verification_token.is_valid is True


@pytest.mark.django_db
def test_register_duplicate_email_fails():
    register_user(
        email="duplicate@example.com",
        password="SecurePassword123!",
    )
    with pytest.raises(EmailAlreadyExistsError):
        register_user(
            email="duplicate@example.com",
            password="AnotherPassword123!",
        )


@pytest.mark.django_db
def test_register_short_password_fails():
    with pytest.raises(PasswordValidationError):
        register_user(
            email="shortpass@example.com",
            password="123",
        )


@pytest.mark.django_db
def test_authenticate_user_success():
    register_user(
        email="authuser@example.com",
        password="SecurePassword123!",
    )
    user, tokens = authenticate_user(
        email="authuser@example.com",
        password="SecurePassword123!",
    )
    assert user.email == "authuser@example.com"
    assert "access" in tokens


@pytest.mark.django_db
def test_authenticate_user_invalid_password():
    register_user(
        email="wrongpass@example.com",
        password="SecurePassword123!",
    )
    with pytest.raises(InvalidCredentialsError):
        authenticate_user(
            email="wrongpass@example.com",
            password="WrongPassword999!",
        )


@pytest.mark.django_db
def test_authenticate_inactive_user_fails():
    user, _, _ = register_user(
        email="inactive@example.com",
        password="SecurePassword123!",
    )
    user.is_active = False
    user.save()

    with pytest.raises(AccountInactiveError):
        authenticate_user(
            email="inactive@example.com",
            password="SecurePassword123!",
        )


@pytest.mark.django_db
def test_verify_email_success():
    user, _, verification_token = register_user(
        email="verify@example.com",
        password="SecurePassword123!",
    )
    assert user.is_verified is False

    verified_user = verify_email(token=verification_token.token)
    assert verified_user.is_verified is True

    # Re-using token must fail
    with pytest.raises(InvalidOrExpiredTokenError):
        verify_email(token=verification_token.token)


@pytest.mark.django_db
def test_password_reset_workflow():
    user, _, _ = register_user(
        email="reset@example.com",
        password="OldPassword123!",
    )
    request_password_reset(email="reset@example.com")
    reset_token = user.password_reset_tokens.first()
    assert reset_token is not None
    assert reset_token.is_valid is True

    confirm_password_reset(token=reset_token.token, new_password="NewSecurePassword123!")

    # Login with new password must succeed
    user_auth, _ = authenticate_user(email="reset@example.com", password="NewSecurePassword123!")
    assert user_auth is not None


@pytest.mark.django_db
def test_update_user_profile():
    user, _, _ = register_user(
        email="profileupdate@example.com",
        password="SecurePassword123!",
        first_name="OldName",
    )
    updated = update_user_profile(
        user=user,
        first_name="NewName",
        phone_number="+1234567890",
        default_currency="EUR",
    )
    assert updated.first_name == "NewName"
    assert updated.phone_number == "+1234567890"
    assert updated.customer_profile.default_currency == "EUR"
