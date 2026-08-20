from django.contrib.auth import get_user_model

from .constants import RoleCode
from .models import Permission, Role, UserRole

User = get_user_model()


def get_all_roles() -> list[Role]:
    """Retrieve all defined roles with their attached permissions."""
    return list(Role.objects.prefetch_related("permissions").all())


def get_all_permissions() -> list[Permission]:
    """Retrieve all registered system permissions."""
    return list(Permission.objects.all())


def get_role_by_code(*, code: str) -> Role | None:
    """Retrieve role by role code."""
    return Role.objects.filter(code=code).prefetch_related("permissions").first()


def get_user_roles(*, user: User) -> list[Role]:
    """Retrieve all roles assigned to a user."""
    if not user.is_authenticated:
        return []
    return [
        ur.role
        for ur in UserRole.objects.filter(user=user)
        .select_related("role")
        .prefetch_related("role__permissions")
    ]


def get_user_role_codes(*, user: User) -> set[str]:
    """Retrieve all role code strings assigned to a user."""
    if not user.is_authenticated:
        return set()
    if user.is_superuser:
        return {code for code, _ in RoleCode.CHOICES}
    return set(UserRole.objects.filter(user=user).values_list("role__code", flat=True))


def get_user_permission_codes(*, user: User) -> set[str]:
    """Retrieve all unique permission code strings granted to a user across their roles."""
    if not user.is_authenticated:
        return set()
    if user.is_superuser:
        return set(Permission.objects.values_list("code", flat=True))

    return set(
        Permission.objects.filter(roles__user_assignments__user=user).values_list("code", flat=True)
    )


def user_has_permission(*, user: User, permission_code: str) -> bool:
    """Check whether a user has a specific permission code."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user_has_any_permission(user=user, permission_codes=[permission_code])


def user_has_any_permission(*, user: User, permission_codes: list[str]) -> bool:
    """Check whether a user has at least one of the specified permission codes."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    user_perms = get_user_permission_codes(user=user)
    return any(p in user_perms for p in permission_codes)


def user_has_any_role(*, user: User, role_codes: list[str]) -> bool:
    """Check whether a user has at least one of the specified roles."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    user_roles = get_user_role_codes(user=user)
    return any(r in user_roles for r in role_codes)
