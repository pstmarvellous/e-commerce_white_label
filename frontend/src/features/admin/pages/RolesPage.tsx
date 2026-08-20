import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminRole } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { Shield } from 'lucide-react';

export const RolesPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: adminKeys.roles(),
    queryFn: adminApi.listRoles,
  });

  const roles: AdminRole[] = data?.roles || [];

  const columns: Column<AdminRole>[] = [
    {
      header: 'Role Code',
      accessor: (r) => (
        <div className="flex items-center gap-2">
          <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600">
            <Shield className="w-4 h-4" />
          </div>
          <div>
            <span className="font-mono font-bold text-slate-900">{r.code}</span>
            <span className="block text-xs text-slate-500">{r.name}</span>
          </div>
        </div>
      ),
    },
    {
      header: 'Description',
      accessor: (r) => <span className="text-sm text-slate-600">{r.description || '-'}</span>,
    },
    {
      header: 'Permissions Scope',
      accessor: (r) => (
        <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-slate-100 text-slate-800">
          {r.permissions_count ?? 'Full Domain'}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Roles & Authorization Matrix</h2>
        <p className="text-xs text-slate-500">
          Role definitions and domain permission scopes enforced authoritatively by backend
        </p>
      </div>

      <DataTable columns={columns} data={roles} isLoading={isLoading} emptyMessage="No roles configured." />
    </div>
  );
};
