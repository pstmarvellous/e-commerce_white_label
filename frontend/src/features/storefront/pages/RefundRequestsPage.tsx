import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { StatusBadge } from '../../admin/components/StatusBadge';
import { RotateCcw } from 'lucide-react';

export const RefundRequestsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.customerRefunds(),
    queryFn: storefrontApi.listCustomerRefunds,
  });

  const refunds = data?.results || [];

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Returns & Refunds</h1>
        <p className="text-xs text-slate-500 mt-1">Review the status of your return requests and reimbursement claims</p>
      </div>

      {isLoading ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2].map((i) => (
            <div key={i} className="h-20 bg-slate-100 rounded-2xl"></div>
          ))}
        </div>
      ) : refunds.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center text-slate-400 space-y-3">
          <RotateCcw className="w-12 h-12 mx-auto text-slate-300 stroke-1" />
          <h3 className="text-base font-bold text-slate-800">No active refund requests</h3>
          <p className="text-xs text-slate-500">
            You can request a return from your individual order details page within the 30-day window.
          </p>
          <Link
            to="/account/orders"
            className="inline-block text-xs font-bold text-indigo-600 hover:text-indigo-700"
          >
            Go to Order History →
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {refunds.map((ref) => (
            <div
              key={ref.id}
              className="bg-white p-5 rounded-3xl border border-slate-200/80 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <span className="font-mono font-bold text-slate-900 text-sm">Order: {ref.order_number}</span>
                  <StatusBadge status={ref.status} />
                </div>
                <p className="text-xs text-slate-600">Reason: {ref.reason}</p>
                <p className="text-[11px] text-slate-400">
                  Requested on {ref.created_at ? new Date(ref.created_at).toLocaleDateString() : '-'}
                </p>
              </div>

              <div className="text-right">
                <span className="text-[11px] font-bold text-slate-400 uppercase block">Requested Amount</span>
                <span className="font-bold text-slate-900 text-sm">
                  ${parseFloat(String(ref.requested_amount)).toFixed(2)}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
