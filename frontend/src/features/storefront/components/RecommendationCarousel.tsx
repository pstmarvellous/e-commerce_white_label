import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { ProductCard } from './ProductCard';
import { Sparkles } from 'lucide-react';

interface RecommendationCarouselProps {
  context: 'HOME_PAGE' | 'PRODUCT_PAGE' | 'CART_PAGE';
  productId?: string;
  limit?: number;
}

export const RecommendationCarousel: React.FC<RecommendationCarouselProps> = ({
  context,
  productId,
  limit = 4,
}) => {
  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.recommendations(context, productId),
    queryFn: () => storefrontApi.getRecommendations({ context, product_id: productId, limit }),
  });

  const sections = data?.sections || [];

  if (isLoading) {
    return (
      <div className="space-y-6 py-8">
        <div className="h-6 bg-slate-200 rounded w-48 animate-pulse"></div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="aspect-square bg-slate-100 rounded-2xl animate-pulse"></div>
          ))}
        </div>
      </div>
    );
  }

  if (sections.length === 0) return null;

  return (
    <div className="space-y-12 py-8">
      {sections.map((section, idx) => {
        if (!section.products || section.products.length === 0) return null;

        return (
          <div key={idx} className="space-y-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-indigo-600" />
                <h3 className="text-xl font-bold text-slate-900 tracking-tight">{section.title}</h3>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
              {section.products.slice(0, limit).map((prod) => (
                <ProductCard key={prod.id} product={prod} />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};
