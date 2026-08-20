import React from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { StorefrontProduct } from '../types';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { useCartStore } from '../store/cartStore';
import { PriceDisplay } from './PriceDisplay';
import { RatingStars } from './RatingStars';
import { ShoppingBag } from 'lucide-react';

interface ProductCardProps {
  product: StorefrontProduct;
}

export const ProductCard: React.FC<ProductCardProps> = ({ product }) => {
  const queryClient = useQueryClient();
  const { cartSessionId, openCartDrawer } = useCartStore();

  const addToCartMutation = useMutation({
    mutationFn: () => {
      const defaultVariant = product.variants?.[0];
      return storefrontApi.addToCart(
        {
          product_id: product.id,
          variant_id: defaultVariant?.id,
          quantity: 1,
        },
        cartSessionId
      );
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storefrontKeys.cart(cartSessionId) });
      openCartDrawer();
    },
  });

  const featureImg =
    product.images?.find((img) => img.is_feature)?.image ||
    product.images?.[0]?.image ||
    'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600&auto=format&fit=crop&q=80';

  return (
    <div className="group bg-white rounded-2xl border border-slate-100/80 hover:border-indigo-100 shadow-sm hover:shadow-xl transition-all duration-300 flex flex-col overflow-hidden">
      {/* Product Image Container */}
      <Link
        to={`/product/${product.slug || product.id}`}
        className="relative aspect-square overflow-hidden bg-slate-50 block"
      >
        <img
          src={featureImg}
          alt={product.name}
          className="w-full h-full object-cover object-center group-hover:scale-105 transition-transform duration-500"
          loading="lazy"
        />
        {product.category && (
          <span className="absolute top-3 left-3 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-white/90 backdrop-blur-md text-slate-800 shadow-sm">
            {product.category.name}
          </span>
        )}
      </Link>

      {/* Product Details */}
      <div className="p-4 flex-1 flex flex-col justify-between">
        <div>
          <RatingStars rating={product.rating || 4.9} count={product.reviews_count || 32} />
          <Link
            to={`/product/${product.slug || product.id}`}
            className="block mt-2 font-bold text-sm text-slate-900 line-clamp-1 group-hover:text-indigo-600 transition"
          >
            {product.name}
          </Link>
          <p className="text-xs text-slate-500 mt-1 line-clamp-1">{product.short_description}</p>
        </div>

        {/* Pricing & Add to Cart */}
        <div className="mt-4 pt-3 border-t border-slate-50 flex items-center justify-between">
          <PriceDisplay price={product.base_price} className="text-sm" />

          <button
            onClick={() => addToCartMutation.mutate()}
            disabled={addToCartMutation.isPending}
            className="p-2 rounded-xl bg-slate-100 text-slate-700 group-hover:bg-indigo-600 group-hover:text-white transition-colors duration-200 shadow-sm"
            title="Quick Add to Cart"
          >
            <ShoppingBag className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
