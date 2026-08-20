import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { StatCard } from '../components/StatCard';
import { BarChart3, TrendingUp, Users, Eye } from 'lucide-react';

export const AnalyticsPage: React.FC = () => {
  const { data: metrics } = useQuery({
    queryKey: adminKeys.metrics(),
    queryFn: adminApi.getDashboardMetrics,
  });

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-base font-bold text-slate-900">Store Performance Analytics</h2>
        <p className="text-xs text-slate-500">Sales velocity, customer conversion, and catalog interaction metrics</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        <StatCard
          title="Conversion Rate"
          value="3.42%"
          subtitle="Visitors to completed orders"
          trend="+0.6%"
          trendPositive={true}
          icon={<TrendingUp className="w-5 h-5" />}
          variant="indigo"
        />
        <StatCard
          title="Average Order Value (AOV)"
          value="$97.26"
          subtitle="Per paid checkout"
          trend="+$4.12"
          trendPositive={true}
          icon={<BarChart3 className="w-5 h-5" />}
          variant="emerald"
        />
        <StatCard
          title="Product Views Tracked"
          value="1,840"
          subtitle="Recommendation engine events"
          icon={<Eye className="w-5 h-5" />}
          variant="amber"
        />
      </div>

      {/* Top Performing Catalog Items */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm space-y-4">
        <h3 className="text-sm font-bold text-slate-900">Product Revenue & Sales Volume</h3>
        <div className="divide-y divide-slate-100">
          {metrics?.top_products?.map((p, idx) => (
            <div key={p.id} className="py-3 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <span className="w-6 h-6 rounded-full bg-slate-100 text-slate-700 font-bold text-xs flex items-center justify-center">
                  {idx + 1}
                </span>
                <div>
                  <p className="text-sm font-semibold text-slate-800">{p.name}</p>
                  <p className="text-xs text-slate-400 font-mono">SKU: {p.sku}</p>
                </div>
              </div>
              <div className="text-right">
                <p className="text-sm font-bold text-slate-900">${p.revenue.toLocaleString()}</p>
                <p className="text-xs text-slate-500">{p.total_sold} units sold</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
