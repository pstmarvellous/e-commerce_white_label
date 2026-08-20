import pytest

from apps.accounts.services import register_user
from apps.authorization.constants import PermissionCode, RoleCode
from apps.authorization.selectors import (
    get_all_permissions,
    get_all_roles,
    get_user_roles,
    user_has_any_role,
    user_has_permission,
)
from apps.authorization.services import (
    RoleNotFoundError,
    assign_role_to_user,
    remove_role_from_user,
    sync_default_roles_and_permissions,
)


@pytest.mark.django_db
def test_sync_default_roles_and_permissions():
    sync_default_roles_and_permissions()

    roles = get_all_roles()
    role_codes = {r.code for r in roles}
    assert RoleCode.SUPER_ADMIN in role_codes
    assert RoleCode.STORE_ADMIN in role_codes
    assert RoleCode.INVENTORY_MANAGER in role_codes

    permissions = get_all_permissions()
    perm_codes = {p.code for p in permissions}
    assert PermissionCode.PRODUCTS_VIEW in perm_codes
    assert PermissionCode.ORDERS_CANCEL in perm_codes


@pytest.mark.django_db
def test_assign_and_remove_role():
    sync_default_roles_and_permissions()
    user, _, _ = register_user(
        email="manager@example.com",
        password="SecurePassword123!",
    )

    # Initial state
    assert len(get_user_roles(user=user)) == 0
    assert user_has_permission(user=user, permission_code=PermissionCode.ORDERS_VIEW) is False

    # Assign Manager role
    assign_role_to_user(user=user, role_code=RoleCode.MANAGER)
    assert user_has_any_role(user=user, role_codes=[RoleCode.MANAGER]) is True
    assert user_has_permission(user=user, permission_code=PermissionCode.ORDERS_VIEW) is True
    assert user_has_permission(user=user, permission_code=PermissionCode.STAFF_MANAGE) is False

    # Remove role
    remove_role_from_user(user=user, role_code=RoleCode.MANAGER)
    assert user_has_any_role(user=user, role_codes=[RoleCode.MANAGER]) is False
    assert user_has_permission(user=user, permission_code=PermissionCode.ORDERS_VIEW) is False


@pytest.mark.django_db
def test_assign_nonexistent_role_raises_error():
    user, _, _ = register_user(
        email="erroruser@example.com",
        password="SecurePassword123!",
    )
    with pytest.raises(RoleNotFoundError):
        assign_role_to_user(user=user, role_code="NON_EXISTENT_ROLE")


@pytest.mark.django_db
def test_superuser_has_all_permissions():
    from apps.accounts.models import User

    superuser = User.objects.create_superuser(
        email="superadmin@example.com",
        password="SuperPassword123!",
    )
    assert user_has_permission(user=superuser, permission_code=PermissionCode.STAFF_MANAGE) is True
    assert user_has_permission(user=superuser, permission_code="any.unregistered.perm") is True
    assert user_has_any_role(user=superuser, role_codes=[RoleCode.SUPER_ADMIN]) is True
