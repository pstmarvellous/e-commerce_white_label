import React from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { PriceDisplay } from '../components/PriceDisplay';
import { ArrowRight, CheckCircle2, PackageCheck, Truck } from 'lucide-react';

export const OrderConfirmationPage: React.FC = () => {
  const { orderId } = useParams<{ orderId: string }>();

  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.customerOrderDetail(orderId || ''),
    queryFn: () => storefrontApi.getCustomerOrderDetails(orderId!),
    enabled: !!orderId,
  });

  const order = data?.order;

  return (
    <div className="max-w-3xl mx-auto px-4 py-16 text-center space-y-8">
      <div className="w-16 h-16 rounded-3xl bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto shadow-md shadow-emerald-500/10">
        <CheckCircle2 className="w-8 h-8" />
      </div>

      <div className="space-y-2">
        <span className="text-xs font-bold uppercase tracking-wider text-emerald-600">
          Order Successfully Confirmed
        </span>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight">
          Thank you for your purchase!
        </h1>
        <p className="text-xs sm:text-sm text-slate-500 max-w-md mx-auto">
          We&rsquo;ve sent an order confirmation receipt with tracking details to{' '}
          <strong className="text-slate-800">{order?.customer_email}</strong>.
        </p>
      </div>

      {/* Summary Box */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-slate-200/80 shadow-lg text-left space-y-6">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <span className="text-[11px] font-bold text-slate-400 uppercase">Order Number</span>
            <p className="font-mono font-bold text-slate-900 text-sm">{order?.order_number || orderId}</p>
          </div>
          <div className="text-right">
            <span className="text-[11px] font-bold text-slate-400 uppercase">Total Paid</span>
            <p className="font-bold text-slate-900 text-base">
              ${parseFloat(String(order?.total_amount || 0)).toFixed(2)}
            </p>
          </div>
        </div>

        {/* Line Items */}
        <div className="divide-y divide-slate-100">
          {order?.items?.map((item) => (
            <div key={item.id} className="py-3 flex items-center justify-between text-xs">
              <div>
                <p className="font-bold text-slate-900">{item.product_name}</p>
                <p className="text-slate-500">
                  {item.variant_name} × {item.quantity}
                </p>
              </div>
              <PriceDisplay price={item.line_total} className="font-bold text-slate-800" />
            </div>
          ))}
        </div>
      </div>

      {/* Next Actions */}
      <div className="flex flex-wrap items-center justify-center gap-4 pt-4">
        <Link
          to="/account/orders"
          className="px-6 py-3 bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 font-bold text-xs rounded-xl transition"
        >
          View Order History
        </Link>
        <Link
          to="/shop"
          className="px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs rounded-xl shadow-md shadow-indigo-600/20 transition flex items-center gap-2"
        >
          <span>Continue Shopping</span>
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
};
