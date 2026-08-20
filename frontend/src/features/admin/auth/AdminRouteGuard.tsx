import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAdminPermissions } from './useAdminPermissions';

interface AdminRouteGuardProps {
  children: React.ReactNode;
}

export const AdminRouteGuard: React.FC<AdminRouteGuardProps> = ({ children }) => {
  const { isAuthenticated, isStaff } = useAdminPermissions();
  const location = useLocation();

  if (!isAuthenticated) {
    // Redirect to login preserving destination
    return <Navigate to="/admin/login" state={{ from: location }} replace />;
  }

  if (!isStaff) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-slate-50 p-6 text-center">
        <div className="max-w-md bg-white p-8 rounded-2xl shadow-xl border border-slate-200">
          <div className="w-16 h-16 bg-red-50 text-red-600 rounded-full flex items-center justify-center mx-auto mb-4 font-bold text-2xl">
            !
          </div>
          <h2 className="text-2xl font-bold text-slate-900 mb-2">Access Forbidden</h2>
          <p className="text-slate-600 mb-6">
            Your account does not have staff permissions to access the CommerceForge Admin Dashboard.
          </p>
          <a
            href="/"
            className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 transition"
          >
            Return to Store
          </a>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
