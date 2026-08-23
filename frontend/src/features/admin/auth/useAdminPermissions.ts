import { useAuthStore } from '../../auth/store/authStore';
import { PermissionCode, RoleCode } from '../../auth/types';

export function useAdminPermissions() {
  const { user, isAuthenticated } = useAuthStore();

  const isSuperAdmin = user?.is_superuser || (user?.roles?.includes('SUPER_ADMIN' as RoleCode) ?? false);
  const isStoreAdmin = user?.roles?.includes('STORE_ADMIN' as RoleCode) ?? false;
  const isManager = user?.roles?.includes('MANAGER' as RoleCode) ?? false;
  const isCustomerCare = user?.roles?.includes('CUSTOMER_CARE' as RoleCode) ?? false;
  const isInventoryManager = user?.roles?.includes('INVENTORY_MANAGER' as RoleCode) ?? false;

  const hasPermission = (permission: PermissionCode): boolean => {
    if (!isAuthenticated || !user) return false;
    if (isSuperAdmin || isStoreAdmin) return true;
    return user.permissions?.includes(permission) ?? false;
  };

  const hasAnyRole = (roles: RoleCode[]): boolean => {
    if (!isAuthenticated || !user) return false;
    if (isSuperAdmin) return true;
    return roles.some((r) => user.roles?.includes(r));
  };

  const isStaff = user?.is_staff || isSuperAdmin || isStoreAdmin || isManager || isCustomerCare || isInventoryManager;

  return {
    user,
    isAuthenticated,
    isStaff,
    isSuperAdmin,
    isStoreAdmin,
    isManager,
    isCustomerCare,
    isInventoryManager,
    hasPermission,
    hasAnyRole,
    canManageCatalog: hasPermission('products.create') || isManager || isStoreAdmin || isSuperAdmin,
    canManageOrders: hasPermission('orders.update') || isManager || isCustomerCare || isStoreAdmin || isSuperAdmin,
    canManageInventory: hasPermission('inventory.update') || isInventoryManager || isStoreAdmin || isSuperAdmin,
    canManageRefunds: hasPermission('refunds.approve') || isCustomerCare || isStoreAdmin || isSuperAdmin,
    canManageStaff: hasPermission('staff.manage') || isStoreAdmin || isSuperAdmin,
    canManageSettings: hasPermission('settings.manage') || isStoreAdmin || isSuperAdmin,
  };
}
