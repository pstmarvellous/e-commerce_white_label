import { useAuthStore } from '../store/authStore';
import { PermissionCode, RoleCode } from '../types';

export function usePermissions() {
  const user = useAuthStore((state) => state.user);

  const hasRole = (role: RoleCode | RoleCode[]): boolean => {
    if (!user || !user.roles) return false;
    const requiredRoles = Array.isArray(role) ? role : [role];
    return requiredRoles.some((r) => user.roles?.includes(r));
  };

  const hasPermission = (permission: PermissionCode | PermissionCode[]): boolean => {
    if (!user || !user.permissions) return false;
    const requiredPermissions = Array.isArray(permission) ? permission : [permission];
    return requiredPermissions.some((p) => user.permissions?.includes(p));
  };

  const isStaff = (): boolean => {
    return hasRole(['SUPER_ADMIN', 'STORE_ADMIN', 'MANAGER', 'CUSTOMER_CARE', 'INVENTORY_MANAGER']);
  };

  return {
    user,
    hasRole,
    hasPermission,
    isStaff,
  };
}
