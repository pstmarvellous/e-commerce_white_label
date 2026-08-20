import React from 'react';
import clsx from 'clsx';

interface StatusBadgeProps {
  status: string;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className }) => {
  const normalized = status.toUpperCase().replace(/\s+/g, '_');

  const getVariant = (s: string) => {
    switch (s) {
      case 'PAYMENT_CONFIRMED':
      case 'DELIVERED':
      case 'SUCCEEDED':
      case 'RESOLVED':
      case 'ACTIVE':
      case 'APPROVED':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200';

      case 'PROCESSING':
      case 'SHIPPED':
      case 'IN_PROGRESS':
      case 'OUT_FOR_DELIVERY':
      case 'UNDER_REVIEW':
        return 'bg-blue-50 text-blue-700 border-blue-200';

      case 'PENDING':
      case 'OPEN':
      case 'DRAFT':
        return 'bg-amber-50 text-amber-700 border-amber-200';

      case 'CANCELLED':
      case 'FAILED':
      case 'REJECTED':
      case 'CLOSED':
      case 'ARCHIVED':
        return 'bg-rose-50 text-rose-700 border-rose-200';

      case 'URGENT':
      case 'HIGH':
        return 'bg-purple-50 text-purple-700 border-purple-200';

      default:
        return 'bg-slate-50 text-slate-700 border-slate-200';
    }
  };

  return (
    <span
      className={clsx(
        'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize',
        getVariant(normalized),
        className
      )}
    >
      {status.toLowerCase().replace(/_/g, ' ')}
    </span>
  );
};
