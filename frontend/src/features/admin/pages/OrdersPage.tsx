import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminOrderSummary } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { OrderDetailModal } from './OrderDetailModal';
import { Eye, Search } from 'lucide-react';

export const OrdersPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null);
  const [currentPage, setCurrentPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.orders({ search, status: statusFilter, page: currentPage }),
    queryFn: () => adminApi.listOrders({ search, status: statusFilter, page: currentPage }),
  });

  const orders: AdminOrderSummary[] = data?.results || (data as any)?.data?.results || [];
  const totalCount = data?.count ?? (data as any)?.data?.count ?? orders.length;

  const columns: Column<AdminOrderSummary>[] = [
    {
      header: 'Order Number',
      accessor: (o) => <span className="font-mono font-bold text-slate-900">{o.order_number}</span>,
    },
    {
      header: 'Customer',
      accessor: (o) => (
        <div>
          <span className="font-medium text-slate-800">{o.customer_email}</span>
          {o.customer_name && <span className="block text-xs text-slate-400">{o.customer_name}</span>}
        </div>
      ),
    },
    {
      header: 'Total Amount',
      accessor: (o) => <span className="font-bold">${parseFloat(String(o.total_amount)).toFixed(2)}</span>,
    },
    {
      header: 'Status',
      accessor: (o) => <StatusBadge status={o.status} />,
    },
    {
      header: 'Date Placed',
      accessor: (o) => (
        <span className="text-xs text-slate-500">
          {o.created_at ? new Date(o.created_at).toLocaleDateString() : '-'}
        </span>
      ),
    },
    {
      header: 'Actions',
      accessor: (o) => (
        <button
          onClick={() => setSelectedOrderId(o.id)}
          className="inline-flex items-center gap-1 px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
        >
          <Eye className="w-3.5 h-3.5" />
          <span>Inspect</span>
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Search & Status Filter Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3 flex-1">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setCurrentPage(1);
              }}
              placeholder="Search by order # or email..."
              className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setCurrentPage(1);
            }}
            className="px-3.5 py-2 bg-white border border-slate-200 rounded-xl text-sm outline-none text-slate-700"
          >
            <option value="">All Statuses</option>
            <option value="PAYMENT_CONFIRMED">Payment Confirmed</option>
            <option value="PROCESSING">Processing</option>
            <option value="SHIPPED">Shipped</option>
            <option value="DELIVERED">Delivered</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>
      </div>

      <DataTable
        columns={columns}
        data={orders}
        isLoading={isLoading}
        totalCount={totalCount}
        currentPage={currentPage}
        pageSize={10}
        onPageChange={setCurrentPage}
        onRowClick={(row) => setSelectedOrderId(row.id)}
        emptyMessage="No customer orders found."
      />

      <OrderDetailModal orderId={selectedOrderId} onClose={() => setSelectedOrderId(null)} />
    </div>
  );
};
