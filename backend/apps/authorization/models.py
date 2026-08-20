from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel

from .constants import RoleCode


class Permission(TimeStampedModel):
    """Discrete system capability (e.g., 'products.create', 'orders.update')."""

    code = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Permission"
        verbose_name_plural = "Permissions"
        ordering = ["code"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Role(TimeStampedModel):
    """Named role entity mapping to a set of permissions."""

    code = models.CharField(max_length=50, unique=True, choices=RoleCode.CHOICES, db_index=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)

    class Meta:
        verbose_name = "Role"
        verbose_name_plural = "Roles"
        ordering = ["code"]

    def __str__(self):
        return self.name


class UserRole(TimeStampedModel):
    """Mapping between a user and an assigned role."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_roles",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name="user_assignments",
    )

    class Meta:
        verbose_name = "User Role"
        verbose_name_plural = "User Roles"
        unique_together = ("user", "role")

    def __str__(self):
        return f"{self.user.email} -> {self.role.name}"
