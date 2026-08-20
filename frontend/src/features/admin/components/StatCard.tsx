import React from 'react';
import clsx from 'clsx';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: string;
  trendPositive?: boolean;
  icon?: React.ReactNode;
  variant?: 'default' | 'indigo' | 'emerald' | 'amber' | 'rose';
  className?: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  trend,
  trendPositive = true,
  icon,
  variant = 'default',
  className,
}) => {
  const getVariantStyles = () => {
    switch (variant) {
      case 'indigo':
        return 'bg-gradient-to-br from-indigo-50 to-indigo-100/40 border-indigo-200 text-indigo-900';
      case 'emerald':
        return 'bg-gradient-to-br from-emerald-50 to-emerald-100/40 border-emerald-200 text-emerald-900';
      case 'amber':
        return 'bg-gradient-to-br from-amber-50 to-amber-100/40 border-amber-200 text-amber-900';
      case 'rose':
        return 'bg-gradient-to-br from-rose-50 to-rose-100/40 border-rose-200 text-rose-900';
      default:
        return 'bg-white border-slate-200/80 text-slate-900';
    }
  };

  return (
    <div
      className={clsx(
        'rounded-2xl p-6 border shadow-sm hover:shadow-md transition-all duration-200 relative overflow-hidden',
        getVariantStyles(),
        className
      )}
    >
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-slate-500">{title}</p>
        {icon && <div className="p-2.5 rounded-xl bg-slate-100/80 text-slate-700">{icon}</div>}
      </div>

      <div className="mt-4 flex items-baseline justify-between">
        <h3 className="text-3xl font-bold tracking-tight text-slate-900">{value}</h3>
        {trend && (
          <span
            className={clsx(
              'text-xs font-semibold px-2 py-0.5 rounded-full',
              trendPositive ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'
            )}
          >
            {trend}
          </span>
        )}
      </div>

      {subtitle && <p className="mt-2 text-xs text-slate-500">{subtitle}</p>}
    </div>
  );
};
