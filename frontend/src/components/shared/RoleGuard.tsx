import React from 'react';
import { usePermissions } from '../../features/auth/hooks/usePermissions';
import { RoleCode } from '../../features/auth/types';

interface RoleGuardProps {
  roles: RoleCode | RoleCode[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export const RoleGuard: React.FC<RoleGuardProps> = ({ roles, fallback = null, children }) => {
  const { hasRole } = usePermissions();

  if (!hasRole(roles)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
};
