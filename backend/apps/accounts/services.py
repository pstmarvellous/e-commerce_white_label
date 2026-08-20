import logging
from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework_simplejwt.tokens import RefreshToken

from .exceptions import (
    AccountInactiveError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidOrExpiredTokenError,
    PasswordValidationError,
)
from .models import CustomerProfile, EmailVerificationToken, PasswordResetToken, User
from .selectors import (
    get_user_by_email,
    get_valid_email_verification_token,
    get_valid_password_reset_token,
)

logger = logging.getLogger(__name__)


def generate_tokens_for_user(*, user: User) -> dict[str, str]:
    """Generate SimpleJWT access and refresh token pair for a user."""
    refresh = RefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


def register_user(
    *,
    email: str,
    password: str,
    first_name: str = "",
    last_name: str = "",
    phone_number: str = "",
) -> tuple[User, dict[str, str], EmailVerificationToken]:
    """Register a new customer account, create profile, and issue verification token."""
    email_clean = email.strip().lower()

    if get_user_by_email(email=email_clean) is not None:
        raise EmailAlreadyExistsError()

    try:
        validate_password(password)
    except DjangoValidationError as e:
        raise PasswordValidationError(message=" ".join(e.messages)) from e

    with transaction.atomic():
        user = User.objects.create_user(
            email=email_clean,
            password=password,
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            phone_number=phone_number.strip() if phone_number else None,
            is_active=True,
            is_verified=False,
        )
        CustomerProfile.objects.create(user=user)
        verification_token = EmailVerificationToken.generate(user=user)

    tokens = generate_tokens_for_user(user=user)
    logger.info("New user registered: %s (ID: %s)", user.email, user.id)

    return user, tokens, verification_token


def authenticate_user(*, email: str, password: str) -> tuple[User, dict[str, str]]:
    """Verify user credentials, enforce active status, and issue token pair."""
    email_clean = email.strip().lower()
    user = get_user_by_email(email=email_clean)

    if user is None or not user.check_password(password):
        raise InvalidCredentialsError()

    if not user.is_active:
        raise AccountInactiveError()

    tokens = generate_tokens_for_user(user=user)
    logger.info("User authenticated: %s", user.email)

    return user, tokens


def verify_email(*, token: str) -> User:
    """Validate verification token, mark user verified, and mark token used."""
    token_record = get_valid_email_verification_token(token=token)

    if token_record is None:
        raise InvalidOrExpiredTokenError("The verification token is invalid or has expired.")

    with transaction.atomic():
        user = token_record.user
        user.is_verified = True
        user.save(update_fields=["is_verified", "updated_at"])

        token_record.is_used = True
        token_record.save(update_fields=["is_used", "updated_at"])

    logger.info("Email verified for user: %s", user.email)
    return user


def request_password_reset(*, email: str) -> None:
    """
    Generate password reset token for existing user.
    Always returns successfully to prevent account enumeration.
    """
    email_clean = email.strip().lower()
    user = get_user_by_email(email=email_clean)

    if user is not None and user.is_active:
        token_record = PasswordResetToken.generate(user=user)
        logger.info(
            "Password reset token issued for user: %s (Token: %s...)",
            user.email,
            token_record.token[:8],
        )


def confirm_password_reset(*, token: str, new_password: str) -> User:
    """Validate reset token, validate new password, and update user password."""
    token_record = get_valid_password_reset_token(token=token)

    if token_record is None:
        raise InvalidOrExpiredTokenError("The password reset token is invalid or has expired.")

    try:
        validate_password(new_password, user=token_record.user)
    except DjangoValidationError as e:
        raise PasswordValidationError(message=" ".join(e.messages)) from e

    with transaction.atomic():
        user = token_record.user
        user.set_password(new_password)
        user.save(update_fields=["password", "updated_at"])

        token_record.is_used = True
        token_record.save(update_fields=["is_used", "updated_at"])

    logger.info("Password successfully reset for user: %s", user.email)
    return user


def update_user_profile(*, user: User, **data: Any) -> User:
    """Update user first_name, last_name, phone_number, and customer_profile attributes."""
    user_fields = ["first_name", "last_name", "phone_number"]
    profile_fields = ["date_of_birth", "default_currency"]

    with transaction.atomic():
        user_updated = False
        for field in user_fields:
            if field in data and data[field] is not None:
                setattr(user, field, data[field])
                user_updated = True

        if user_updated:
            user.save()

        profile, _ = CustomerProfile.objects.get_or_create(user=user)
        profile_updated = False
        for field in profile_fields:
            if field in data and data[field] is not None:
                setattr(profile, field, data[field])
                profile_updated = True

        if "avatar" in data and data["avatar"] is not None:
            profile.avatar = data["avatar"]
            profile_updated = True

        if profile_updated:
            profile.save()

        user.customer_profile = profile

    return user


def revoke_refresh_token(*, refresh_token: str) -> None:
    """Blacklist a refresh token on logout."""
    if not refresh_token:
        return
    token = RefreshToken(refresh_token)
    token.blacklist()
