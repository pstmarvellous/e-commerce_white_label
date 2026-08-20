import React from 'react';
import { StorefrontVariant } from '../types';

interface GenericVariantSelectorProps {
  variants: StorefrontVariant[];
  selectedVariant: StorefrontVariant | null;
  onSelectVariant: (variant: StorefrontVariant) => void;
}

export const GenericVariantSelector: React.FC<GenericVariantSelectorProps> = ({
  variants,
  selectedVariant,
  onSelectVariant,
}) => {
  if (!variants || variants.length <= 1) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <label className="text-xs font-bold uppercase tracking-wider text-slate-700">
          Select Option / Configuration
        </label>
        {selectedVariant && (
          <span className="text-xs text-indigo-600 font-semibold font-mono">
            SKU: {selectedVariant.sku}
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {variants.map((v) => {
          const isSelected = selectedVariant?.id === v.id;
          const isAvailable = (v.available_stock ?? 1) > 0;

          return (
            <button
              key={v.id}
              type="button"
              onClick={() => onSelectVariant(v)}
              disabled={!isAvailable}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-all duration-200 ${
                isSelected
                  ? 'bg-slate-900 text-white border-slate-900 shadow-md ring-2 ring-indigo-500/30'
                  : isAvailable
                  ? 'bg-white text-slate-700 border-slate-200 hover:border-slate-300 hover:bg-slate-50'
                  : 'bg-slate-50 text-slate-400 border-slate-200 cursor-not-allowed line-through opacity-60'
              }`}
            >
              <span>{v.name || v.sku}</span>
              <span className="ml-2 font-mono text-[11px] opacity-80">
                ${parseFloat(String(v.effective_price)).toFixed(2)}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
