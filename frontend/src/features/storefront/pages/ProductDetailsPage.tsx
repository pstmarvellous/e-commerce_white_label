import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { StorefrontVariant } from '../types';
import { useCartStore } from '../store/cartStore';
import { GenericVariantSelector } from '../components/GenericVariantSelector';
import { PriceDisplay } from '../components/PriceDisplay';
import { RatingStars } from '../components/RatingStars';
import { RecommendationCarousel } from '../components/RecommendationCarousel';
import {
  Check,
  CheckCircle2,
  ChevronRight,
  Minus,
  Plus,
  RotateCcw,
  ShieldCheck,
  ShoppingBag,
  Truck,
} from 'lucide-react';

export const ProductDetailsPage: React.FC = () => {
  const { idOrSlug } = useParams<{ idOrSlug: string }>();
  const queryClient = useQueryClient();
  const { cartSessionId, openCartDrawer } = useCartStore();

  const [selectedVariant, setSelectedVariant] = useState<StorefrontVariant | null>(null);
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [quantity, setQuantity] = useState(1);
  const [addedSuccess, setAddedSuccess] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.productDetail(idOrSlug || ''),
    queryFn: () => storefrontApi.getProductDetails(idOrSlug!),
    enabled: !!idOrSlug,
  });

  const product = data?.product;

  useEffect(() => {
    if (product) {
      // Auto-select first variant
      if (product.variants?.length > 0) {
        setSelectedVariant(product.variants[0]);
      }
      // Auto-select main image
      const mainImg = product.images?.[0]?.image;
      if (mainImg) setSelectedImage(mainImg);

      // Track product view for backend recommendation models
      storefrontApi.trackProductView(product.id, cartSessionId);
    }
  }, [product, cartSessionId]);

  const addToCartMutation = useMutation({
    mutationFn: () =>
      storefrontApi.addToCart(
        {
          product_id: product!.id,
          variant_id: selectedVariant?.id,
          quantity,
        },
        cartSessionId
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storefrontKeys.cart(cartSessionId) });
      setAddedSuccess(true);
      setTimeout(() => setAddedSuccess(false), 2500);
      openCartDrawer();
    },
  });

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-16 animate-pulse space-y-8">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
          <div className="aspect-square bg-slate-100 rounded-3xl"></div>
          <div className="space-y-4">
            <div className="h-8 bg-slate-200 rounded w-3/4"></div>
            <div className="h-6 bg-slate-100 rounded w-1/4"></div>
            <div className="h-24 bg-slate-100 rounded"></div>
          </div>
        </div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-20 text-center">
        <h2 className="text-2xl font-bold text-slate-800">Product Not Found</h2>
        <Link to="/shop" className="mt-4 inline-block text-sm font-bold text-indigo-600">
          Return to Catalog →
        </Link>
      </div>
    );
  }

  const effectivePrice = selectedVariant?.effective_price ?? product.base_price;
  const currentImage =
    selectedImage ||
    product.images?.[0]?.image ||
    'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=800&auto=format&fit=crop&q=80';

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-16">
      {/* Breadcrumbs */}
      <nav className="flex items-center gap-2 text-xs text-slate-500 font-medium">
        <Link to="/" className="hover:text-slate-900">
          Home
        </Link>
        <ChevronRight className="w-3.5 h-3.5" />
        <Link to="/shop" className="hover:text-slate-900">
          Shop
        </Link>
        {product.category && (
          <>
            <ChevronRight className="w-3.5 h-3.5" />
            <Link to={`/category/${product.category.slug}`} className="hover:text-slate-900">
              {product.category.name}
            </Link>
          </>
        )}
        <ChevronRight className="w-3.5 h-3.5" />
        <span className="font-bold text-slate-900 truncate max-w-xs">{product.name}</span>
      </nav>

      {/* Product Hero Details Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-start">
        {/* Images Gallery */}
        <div className="space-y-4">
          <div className="aspect-square rounded-3xl overflow-hidden bg-slate-100 border border-slate-100 shadow-md">
            <img src={currentImage} alt={product.name} className="w-full h-full object-cover object-center" />
          </div>

          {product.images?.length > 1 && (
            <div className="flex gap-3 overflow-x-auto pb-2">
              {product.images.map((img) => (
                <button
                  key={img.id}
                  onClick={() => setSelectedImage(img.image)}
                  className={`w-20 h-20 rounded-xl overflow-hidden border-2 flex-shrink-0 transition ${
                    selectedImage === img.image ? 'border-indigo-600 ring-2 ring-indigo-500/20' : 'border-slate-200 opacity-70'
                  }`}
                >
                  <img src={img.image} alt={img.alt_text} className="w-full h-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Product Information & Purchase Controls */}
        <div className="space-y-6">
          <div>
            <RatingStars rating={product.rating || 4.9} count={product.reviews_count || 48} />
            <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight mt-2">
              {product.name}
            </h1>
            <p className="text-xs text-slate-400 font-mono mt-1">Master SKU: {product.sku}</p>
          </div>

          <div className="pb-4 border-b border-slate-100">
            <PriceDisplay price={effectivePrice} className="text-2xl sm:text-3xl" />
          </div>

          <p className="text-sm text-slate-600 leading-relaxed">
            {product.description || product.short_description}
          </p>

          {/* Dynamic Generic Variant Selectors (Size, Color, RAM, Storage, etc.) */}
          <GenericVariantSelector
            variants={product.variants}
            selectedVariant={selectedVariant}
            onSelectVariant={setSelectedVariant}
          />

          {/* Quantity and Add to Cart Stepper */}
          <div className="space-y-4 pt-4 border-t border-slate-100">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 bg-slate-100 rounded-xl p-1.5 border border-slate-200">
                <button
                  onClick={() => setQuantity((q) => Math.max(q - 1, 1))}
                  className="p-1.5 rounded-lg bg-white text-slate-700 hover:text-slate-900 shadow-sm"
                >
                  <Minus className="w-4 h-4" />
                </button>
                <span className="w-8 text-center text-sm font-bold text-slate-900">{quantity}</span>
                <button
                  onClick={() => setQuantity((q) => q + 1)}
                  className="p-1.5 rounded-lg bg-white text-slate-700 hover:text-slate-900 shadow-sm"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </div>

              <button
                onClick={() => addToCartMutation.mutate()}
                disabled={addToCartMutation.isPending}
                className="flex-1 py-3.5 px-6 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/25 hover:scale-[1.02] transition-all duration-200 disabled:opacity-50"
              >
                {addedSuccess ? <Check className="w-5 h-5 text-emerald-300" /> : <ShoppingBag className="w-5 h-5" />}
                <span>{addToCartMutation.isPending ? 'Adding...' : addedSuccess ? 'Added to Cart!' : 'Add to Cart'}</span>
              </button>
            </div>
          </div>

          {/* Trust Guarantees */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-6 border-t border-slate-100 text-xs text-slate-600">
            <div className="flex items-center gap-2">
              <Truck className="w-4 h-4 text-indigo-600" />
              <span>Fast 2-4 Day Delivery</span>
            </div>
            <div className="flex items-center gap-2">
              <RotateCcw className="w-4 h-4 text-amber-500" />
              <span>30-Day Money Back Guarantee</span>
            </div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>100% Secure Checkout Guarantee</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-purple-600" />
              <span>Verified Authentic Merchandise</span>
            </div>
          </div>
        </div>
      </div>

      {/* Multi-Section Recommendations (Frequently Bought Together, Similar Products, Popular) */}
      <section className="pt-10 border-t border-slate-100">
        <RecommendationCarousel context="PRODUCT_PAGE" productId={product.id} limit={4} />
      </section>
    </div>
  );
};
