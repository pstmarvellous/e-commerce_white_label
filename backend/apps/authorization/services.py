import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status

from apps.common.exceptions import ApplicationError

from .constants import DEFAULT_ROLE_PERMISSIONS, RoleCode
from .models import Permission, Role, UserRole

User = get_user_model()
logger = logging.getLogger(__name__)


class RoleNotFoundError(ApplicationError):
    def __init__(self, message: str = "Role not found."):
        super().__init__(
            message=message, code="ROLE_NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND
        )


class PermissionNotFoundError(ApplicationError):
    def __init__(self, message: str = "Permission not found."):
        super().__init__(
            message=message, code="PERMISSION_NOT_FOUND", status_code=status.HTTP_404_NOT_FOUND
        )


def create_permission(*, code: str, name: str, description: str = "") -> Permission:
    """Create or update a system permission."""
    permission, created = Permission.objects.update_or_create(
        code=code.strip(),
        defaults={"name": name.strip(), "description": description.strip()},
    )
    return permission


def create_role(
    *,
    code: str,
    name: str,
    description: str = "",
    permission_codes: list[str] | None = None,
) -> Role:
    """Create or update a system role and link permission codes."""
    with transaction.atomic():
        role, _ = Role.objects.update_or_create(
            code=code.strip(),
            defaults={"name": name.strip(), "description": description.strip()},
        )
        if permission_codes is not None:
            perms = Permission.objects.filter(code__in=permission_codes)
            role.permissions.set(perms)

    return role


def assign_role_to_user(*, user: User, role_code: str) -> UserRole:
    """Assign a role to a user."""
    role = Role.objects.filter(code=role_code).first()
    if not role:
        raise RoleNotFoundError(f"Role '{role_code}' does not exist.")

    user_role, created = UserRole.objects.get_or_create(user=user, role=role)
    if created:
        logger.info("Assigned role '%s' to user: %s", role.code, user.email)
    return user_role


def remove_role_from_user(*, user: User, role_code: str) -> None:
    """Remove a role assignment from a user."""
    deleted_count, _ = UserRole.objects.filter(user=user, role__code=role_code).delete()
    if deleted_count > 0:
        logger.info("Removed role '%s' from user: %s", role_code, user.email)


def sync_default_roles_and_permissions() -> None:
    """Bootstrap default permissions and assign them to system roles."""
    with transaction.atomic():
        # 1. Create all unique permissions
        all_perm_codes = set()
        for perms in DEFAULT_ROLE_PERMISSIONS.values():
            all_perm_codes.update(perms)

        for code in all_perm_codes:
            # Human readable name from permission code (e.g., 'products.create' -> 'Products Create')
            parts = code.split(".")
            name = f"{parts[0].capitalize()} {parts[1].capitalize()}" if len(parts) > 1 else code
            create_permission(code=code, name=name, description=f"Allows {code} operations.")

        # 2. Create roles and link permissions
        for role_code, _ in RoleCode.CHOICES:
            name = role_code.replace("_", " ").title()
            permission_codes = DEFAULT_ROLE_PERMISSIONS.get(role_code, [])
            create_role(
                code=role_code,
                name=name,
                description=f"System role for {name}.",
                permission_codes=permission_codes,
            )

    logger.info("Default roles and permissions synchronized successfully.")
