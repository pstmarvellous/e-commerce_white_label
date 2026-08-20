import secrets
from datetime import timedelta

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """Primary User model for CommerceForge."""

    email = models.EmailField(unique=True, db_index=True)
    phone_number = models.CharField(max_length=30, blank=True, null=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["-created_at"]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email


class CustomerProfile(TimeStampedModel):
    """Customer-specific profile attributes."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="customer_profile")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    default_currency = models.CharField(max_length=3, default="USD")

    def __str__(self):
        return f"Profile: {self.user.email}"


class Address(TimeStampedModel):
    """Customer shipping and billing address records."""

    ADDRESS_TYPE_CHOICES = (
        ("SHIPPING", "Shipping"),
        ("BILLING", "Billing"),
        ("BOTH", "Both"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    address_type = models.CharField(max_length=20, choices=ADDRESS_TYPE_CHOICES, default="SHIPPING")
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=30)
    street_address_1 = models.CharField(max_length=255)
    street_address_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state_or_province = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Address"
        verbose_name_plural = "Addresses"
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.full_name}, {self.street_address_1}, {self.city}"


class EmailVerificationToken(TimeStampedModel):
    """Token for email address verification."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verification_tokens")
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Email Verification Token"
        verbose_name_plural = "Email Verification Tokens"

    @classmethod
    def generate(cls, user: User, hours_valid: int = 24) -> "EmailVerificationToken":
        token = secrets.token_urlsafe(48)
        expires_at = timezone.now() + timedelta(hours=hours_valid)
        return cls.objects.create(user=user, token=token, expires_at=expires_at)

    @property
    def is_valid(self) -> bool:
        return not self.is_used and timezone.now() < self.expires_at


class PasswordResetToken(TimeStampedModel):
    """Token for secure password reset."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_reset_tokens")
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Password Reset Token"
        verbose_name_plural = "Password Reset Tokens"

    @classmethod
    def generate(cls, user: User, hours_valid: int = 1) -> "PasswordResetToken":
        token = secrets.token_urlsafe(48)
        expires_at = timezone.now() + timedelta(hours=hours_valid)
        return cls.objects.create(user=user, token=token, expires_at=expires_at)

    @property
    def is_valid(self) -> bool:
        return not self.is_used and timezone.now() < self.expires_at
