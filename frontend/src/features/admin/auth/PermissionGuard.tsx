import React from 'react';
import { PermissionCode, RoleCode } from '../../auth/types';
import { useAdminPermissions } from './useAdminPermissions';

interface PermissionGuardProps {
  permission?: PermissionCode;
  roles?: RoleCode[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export const PermissionGuard: React.FC<PermissionGuardProps> = ({
  permission,
  roles,
  fallback = null,
  children,
}) => {
  const { hasPermission, hasAnyRole } = useAdminPermissions();

  if (permission && !hasPermission(permission)) {
    return <>{fallback}</>;
  }

  if (roles && !hasAnyRole(roles)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
};
