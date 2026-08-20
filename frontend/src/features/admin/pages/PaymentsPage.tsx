import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminPayment } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { CreditCard } from 'lucide-react';

export const PaymentsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: adminKeys.payments(),
    queryFn: () => adminApi.listPayments(),
  });

  const payments: AdminPayment[] = data?.results || (data as any)?.data?.results || [];

  const columns: Column<AdminPayment>[] = [
    {
      header: 'Payment Reference',
      accessor: (p) => (
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-emerald-50 text-emerald-600">
            <CreditCard className="w-4 h-4" />
          </div>
          <div>
            <span className="font-mono font-bold text-slate-900">{p.reference}</span>
            <span className="block text-xs text-slate-400 font-mono">Order: {p.order_number}</span>
          </div>
        </div>
      ),
    },
    {
      header: 'Gateway Provider',
      accessor: (p) => (
        <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800 uppercase">
          {p.provider}
        </span>
      ),
    },
    {
      header: 'Amount',
      accessor: (p) => (
        <span className="font-bold text-slate-900">
          ${parseFloat(String(p.amount)).toFixed(2)} {p.currency}
        </span>
      ),
    },
    {
      header: 'Status',
      accessor: (p) => <StatusBadge status={p.status} />,
    },
    {
      header: 'Processed At',
      accessor: (p) => (
        <span className="text-xs text-slate-500">
          {p.created_at ? new Date(p.created_at).toLocaleString() : '-'}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Payment Transactions</h2>
        <p className="text-xs text-slate-500">Authoritative payment records across Stripe, Paystack, and COD</p>
      </div>

      <DataTable columns={columns} data={payments} isLoading={isLoading} emptyMessage="No payment transactions logged." />
    </div>
  );
};
