import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { StatusBadge } from '../../admin/components/StatusBadge';
import { ChevronRight, Package, ShoppingBag } from 'lucide-react';

export const OrderHistoryPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.customerOrders(),
    queryFn: storefrontApi.listCustomerOrders,
  });

  const orders = data?.results || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Order History</h1>
        <p className="text-xs text-slate-500 mt-1">Review your past purchases, shipment progress, and invoices</p>
      </div>

      {isLoading ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 bg-slate-100 rounded-3xl"></div>
          ))}
        </div>
      ) : orders.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center text-slate-400 space-y-3">
          <ShoppingBag className="w-12 h-12 mx-auto text-slate-300 stroke-1" />
          <h3 className="text-base font-bold text-slate-800">You haven&rsquo;t placed any orders yet</h3>
          <Link to="/shop" className="inline-block text-xs font-bold text-indigo-600 hover:text-indigo-700">
            Start Shopping →
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((order) => (
            <div
              key={order.id}
              className="bg-white p-5 sm:p-6 rounded-3xl border border-slate-200/80 shadow-sm hover:border-indigo-200 transition flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <span className="font-mono font-bold text-slate-900 text-sm">{order.order_number}</span>
                  <StatusBadge status={order.status} />
                </div>
                <p className="text-xs text-slate-500">
                  Placed on {order.created_at ? new Date(order.created_at).toLocaleDateString() : '-'} •{' '}
                  {order.delivery_option}
                </p>
              </div>

              <div className="flex items-center gap-6 w-full sm:w-auto justify-between sm:justify-end border-t sm:border-t-0 pt-3 sm:pt-0 border-slate-100">
                <div className="text-right">
                  <span className="text-[11px] font-bold text-slate-400 uppercase block">Total</span>
                  <span className="font-bold text-slate-900 text-sm">
                    ${parseFloat(String(order.total_amount)).toFixed(2)}
                  </span>
                </div>

                <Link
                  to={`/account/orders/${order.id}`}
                  className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-xs font-bold transition flex items-center gap-1.5"
                >
                  <span>Details</span>
                  <ChevronRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
