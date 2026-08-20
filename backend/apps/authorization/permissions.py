from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request

from .constants import PermissionCode, RoleCode
from .selectors import (
    user_has_any_permission,
    user_has_any_role,
    user_has_permission,
)


class RequirePermission:
    """Factory to produce DRF BasePermission classes for specific permission codes."""

    def __call__(self, *permission_codes: str) -> type[BasePermission]:
        class DynamicPermission(BasePermission):
            def has_permission(self, request: Request, view: Any) -> bool:
                if not request.user or not request.user.is_authenticated:
                    return False
                return user_has_any_permission(
                    user=request.user, permission_codes=list(permission_codes)
                )

        DynamicPermission.__name__ = f"RequirePermission_{'_'.join(permission_codes)}"
        return DynamicPermission


require_permission = RequirePermission()


class RequireRole:
    """Factory to produce DRF BasePermission classes for specific roles."""

    def __call__(self, *role_codes: str) -> type[BasePermission]:
        class DynamicRole(BasePermission):
            def has_permission(self, request: Request, view: Any) -> bool:
                if not request.user or not request.user.is_authenticated:
                    return False
                return user_has_any_role(user=request.user, role_codes=list(role_codes))

        DynamicRole.__name__ = f"RequireRole_{'_'.join(role_codes)}"
        return DynamicRole


require_role = RequireRole()


class IsSuperAdmin(BasePermission):
    """Allows access only to Super Admins."""

    def has_permission(self, request: Request, view: Any) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or user_has_any_role(user=request.user, role_codes=[RoleCode.SUPER_ADMIN])
            )
        )


class IsStoreAdmin(BasePermission):
    """Allows access to Store Admins and Super Admins."""

    def has_permission(self, request: Request, view: Any) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_superuser
                or user_has_any_role(
                    user=request.user,
                    role_codes=[RoleCode.SUPER_ADMIN, RoleCode.STORE_ADMIN],
                )
            )
        )


class IsStaffMember(BasePermission):
    """Allows access to any internal operational staff role."""

    STAFF_ROLES = [
        RoleCode.SUPER_ADMIN,
        RoleCode.STORE_ADMIN,
        RoleCode.MANAGER,
        RoleCode.CUSTOMER_CARE,
        RoleCode.INVENTORY_MANAGER,
    ]

    def has_permission(self, request: Request, view: Any) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_staff
                or request.user.is_superuser
                or user_has_any_role(user=request.user, role_codes=self.STAFF_ROLES)
            )
        )


class IsOwnerOrStaff(BasePermission):
    """
    Object-level permission allowing access if the requesting user is:
    1. The owner of the object (via owner_field attribute on the object or view), OR
    2. An operational staff member with relevant permission.
    """

    owner_field = "user"
    staff_permission: str = ""

    def __init__(self, owner_field: str = "user", staff_permission: str = ""):
        self.owner_field = owner_field
        self.staff_permission = staff_permission

    def has_permission(self, request: Request, view: Any) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request: Request, view: Any, obj: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        # Check staff permission override
        if self.staff_permission and user_has_permission(
            user=request.user, permission_code=self.staff_permission
        ):
            return True

        # Check object ownership
        owner = getattr(obj, self.owner_field, None)
        if owner == request.user:
            return True

        # If obj itself is the user
        if obj == request.user:
            return True

        return False


# Domain-specific convenience permission classes
class CanManageProducts(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return user_has_permission(
                user=request.user, permission_code=PermissionCode.PRODUCTS_VIEW
            )
        return user_has_any_permission(
            user=request.user,
            permission_codes=[
                PermissionCode.PRODUCTS_CREATE,
                PermissionCode.PRODUCTS_UPDATE,
                PermissionCode.PRODUCTS_DELETE,
            ],
        )


class CanManageOrders(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return user_has_permission(
                user=request.user, permission_code=PermissionCode.ORDERS_VIEW
            )
        return user_has_any_permission(
            user=request.user,
            permission_codes=[PermissionCode.ORDERS_UPDATE, PermissionCode.ORDERS_CANCEL],
        )


class CanManageInventory(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return user_has_permission(
                user=request.user, permission_code=PermissionCode.INVENTORY_VIEW
            )
        return user_has_permission(
            user=request.user, permission_code=PermissionCode.INVENTORY_UPDATE
        )


class CanProcessRefunds(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return user_has_permission(
                user=request.user, permission_code=PermissionCode.REFUNDS_VIEW
            )
        return user_has_any_permission(
            user=request.user,
            permission_codes=[PermissionCode.REFUNDS_APPROVE, PermissionCode.REFUNDS_REJECT],
        )


class CanManageStaff(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        return user_has_permission(user=request.user, permission_code=PermissionCode.STAFF_MANAGE)


class CanManageSettings(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        return user_has_permission(
            user=request.user, permission_code=PermissionCode.SETTINGS_MANAGE
        )
