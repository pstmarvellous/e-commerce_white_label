import React from 'react';
import { usePermissions } from '../../features/auth/hooks/usePermissions';
import { PermissionCode } from '../../features/auth/types';

interface PermissionGuardProps {
  permissions: PermissionCode | PermissionCode[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export const PermissionGuard: React.FC<PermissionGuardProps> = ({
  permissions,
  fallback = null,
  children,
}) => {
  const { hasPermission } = usePermissions();

  if (!hasPermission(permissions)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
};
