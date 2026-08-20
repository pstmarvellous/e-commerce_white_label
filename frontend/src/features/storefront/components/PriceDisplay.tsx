import React from 'react';

interface PriceDisplayProps {
  price: string | number;
  currency?: string;
  originalPrice?: string | number;
  className?: string;
}

export const PriceDisplay: React.FC<PriceDisplayProps> = ({
  price,
  currency = '$',
  originalPrice,
  className = '',
}) => {
  const numPrice = typeof price === 'number' ? price : parseFloat(price) || 0;
  const numOriginal = originalPrice ? (typeof originalPrice === 'number' ? originalPrice : parseFloat(originalPrice) || 0) : null;

  return (
    <div className={`flex items-baseline gap-2 ${className}`}>
      <span className="font-bold text-slate-900">
        {currency}
        {numPrice.toFixed(2)}
      </span>
      {numOriginal && numOriginal > numPrice && (
        <span className="text-xs text-slate-400 line-through">
          {currency}
          {numOriginal.toFixed(2)}
        </span>
      )}
    </div>
  );
};
