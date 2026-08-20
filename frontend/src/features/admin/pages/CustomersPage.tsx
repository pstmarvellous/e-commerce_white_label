import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminStaffUser } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { CheckCircle2, Search, User, XCircle } from 'lucide-react';

export const CustomersPage: React.FC = () => {
  const [search, setSearch] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.staff(),
    queryFn: adminApi.listStaffUsers,
  });

  const users: AdminStaffUser[] = data?.users || [];
  const customers = users.filter((u) => !u.is_staff);

  const columns: Column<AdminStaffUser>[] = [
    {
      header: 'Customer',
      accessor: (c) => (
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-slate-100 text-slate-600 flex items-center justify-center font-bold text-xs">
            <User className="w-4 h-4" />
          </div>
          <div>
            <span className="font-bold text-slate-900">
              {c.first_name ? `${c.first_name} ${c.last_name}` : c.email.split('@')[0]}
            </span>
            <span className="block text-xs text-slate-400">{c.email}</span>
          </div>
        </div>
      ),
    },
    {
      header: 'Account Status',
      accessor: (c) =>
        c.is_active ? (
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-600">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Active</span>
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600">
            <XCircle className="w-3.5 h-3.5" />
            <span>Suspended</span>
          </span>
        ),
    },
    {
      header: 'Registered At',
      accessor: (c) => (
        <span className="text-xs text-slate-500">
          {c.created_at ? new Date(c.created_at).toLocaleDateString() : '-'}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Customer Directory</h2>
          <p className="text-xs text-slate-500">Registered store shoppers and customer accounts</p>
        </div>

        <div className="relative w-72">
          <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search customers..."
            className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
        </div>
      </div>

      <DataTable columns={columns} data={customers} isLoading={isLoading} emptyMessage="No customers registered." />
    </div>
  );
};
