from .models import CustomerProfile, EmailVerificationToken, PasswordResetToken, User


def get_user_by_email(*, email: str) -> User | None:
    """Retrieve user by normalized email."""
    if not email:
        return None
    return User.objects.filter(email__iexact=email.strip()).first()


def get_user_by_id(*, user_id: str) -> User | None:
    """Retrieve user by ID."""
    return User.objects.filter(id=user_id).first()


def get_user_profile(*, user: User) -> CustomerProfile:
    """Retrieve or create customer profile for a given user."""
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    return profile


def get_valid_email_verification_token(*, token: str) -> EmailVerificationToken | None:
    """Retrieve unused, non-expired email verification token."""
    record = (
        EmailVerificationToken.objects.filter(token=token, is_used=False)
        .select_related("user")
        .first()
    )
    if record and record.is_valid:
        return record
    return None


def get_valid_password_reset_token(*, token: str) -> PasswordResetToken | None:
    """Retrieve unused, non-expired password reset token."""
    record = (
        PasswordResetToken.objects.filter(token=token, is_used=False).select_related("user").first()
    )
    if record and record.is_valid:
        return record
    return None
