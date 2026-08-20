import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';
import {
  CreditCard,
  DollarSign,
  Headphones,
  Layers,
  Package,
  RotateCcw,
  ShoppingBag,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export const DashboardPage: React.FC = () => {
  const { data: metrics, isLoading } = useQuery({
    queryKey: adminKeys.metrics(),
    queryFn: adminApi.getDashboardMetrics,
  });

  return (
    <div className="space-y-8">
      {/* KPI Overview Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatCard
          title="Total Revenue"
          value={`$${(metrics?.total_revenue || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`}
          subtitle="All-time gross sales"
          trend="+12.4% this month"
          trendPositive={true}
          icon={<DollarSign className="w-5 h-5" />}
          variant="indigo"
        />
        <StatCard
          title="Total Orders"
          value={metrics?.total_orders || 0}
          subtitle={`${metrics?.pending_orders || 0} pending processing`}
          trend="+8.1%"
          trendPositive={true}
          icon={<ShoppingBag className="w-5 h-5" />}
          variant="emerald"
        />
        <StatCard
          title="Low Stock Alerts"
          value={metrics?.low_stock_count || 0}
          subtitle="Variants near threshold"
          trend={metrics?.low_stock_count ? 'Action required' : 'Healthy'}
          trendPositive={!metrics?.low_stock_count}
          icon={<Layers className="w-5 h-5" />}
          variant="amber"
        />
        <StatCard
          title="Support Tickets"
          value={metrics?.open_support_tickets || 0}
          subtitle={`${metrics?.pending_refunds || 0} pending refund review`}
          icon={<Headphones className="w-5 h-5" />}
          variant="rose"
        />
      </div>

      {/* Main Insights Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Sales Performance Chart / Trend */}
        <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h2 className="text-base font-bold text-slate-900">Weekly Revenue Trend</h2>
              <p className="text-xs text-slate-500">Aggregated order volume by day</p>
            </div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-indigo-50 text-indigo-700">
              Live Gateway Sync
            </span>
          </div>

          <div className="h-64 flex items-end justify-between gap-3 pt-6 px-2">
            {metrics?.sales_trend?.map((item, idx) => {
              const maxRev = 5000;
              const heightPct = Math.min(Math.max((item.revenue / maxRev) * 100, 15), 100);
              return (
                <div key={idx} className="flex-1 flex flex-col items-center gap-2 group">
                  <div className="text-[11px] font-medium text-slate-400 group-hover:text-indigo-600 transition">
                    ${item.revenue}
                  </div>
                  <div className="w-full bg-slate-100 rounded-t-lg h-44 flex items-end overflow-hidden">
                    <div
                      style={{ height: `${heightPct}%` }}
                      className="w-full bg-gradient-to-t from-indigo-600 to-indigo-400 group-hover:from-indigo-700 group-hover:to-indigo-500 rounded-t-lg transition-all duration-300"
                    />
                  </div>
                  <span className="text-xs font-medium text-slate-600">{item.date}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Top Selling Products */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-slate-900">Top Products</h2>
            <Link to="/admin/products" className="text-xs font-semibold text-indigo-600 hover:text-indigo-700">
              View all
            </Link>
          </div>

          <div className="flex-1 divide-y divide-slate-100 overflow-y-auto">
            {metrics?.top_products?.map((prod) => (
              <div key={prod.id} className="py-3 flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold text-slate-800 line-clamp-1">{prod.name}</p>
                  <p className="text-xs text-slate-400 font-mono">SKU: {prod.sku}</p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-bold text-slate-900">${prod.revenue.toLocaleString()}</p>
                  <p className="text-xs text-slate-500">{prod.total_sold} sold</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Quick Access Tiles */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Link
          to="/admin/orders"
          className="p-5 bg-white border border-slate-200/80 rounded-2xl hover:border-indigo-300 hover:shadow-md transition flex items-center gap-4"
        >
          <div className="p-3 bg-indigo-50 text-indigo-600 rounded-xl">
            <Package className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-slate-900">Fulfill Orders</h4>
            <p className="text-xs text-slate-500">Transition & track shipments</p>
          </div>
        </Link>

        <Link
          to="/admin/refunds"
          className="p-5 bg-white border border-slate-200/80 rounded-2xl hover:border-indigo-300 hover:shadow-md transition flex items-center gap-4"
        >
          <div className="p-3 bg-rose-50 text-rose-600 rounded-xl">
            <RotateCcw className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-slate-900">Process Refunds</h4>
            <p className="text-xs text-slate-500">Review claims & disburse</p>
          </div>
        </Link>

        <Link
          to="/admin/support"
          className="p-5 bg-white border border-slate-200/80 rounded-2xl hover:border-indigo-300 hover:shadow-md transition flex items-center gap-4"
        >
          <div className="p-3 bg-purple-50 text-purple-600 rounded-xl">
            <Headphones className="w-6 h-6" />
          </div>
          <div>
            <h4 className="text-sm font-bold text-slate-900">Customer Support</h4>
            <p className="text-xs text-slate-500">Chat tickets & inquiries</p>
          </div>
        </Link>
      </div>
    </div>
  );
};
