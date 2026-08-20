import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { ProductCard } from '../components/ProductCard';
import { RecommendationCarousel } from '../components/RecommendationCarousel';
import { ArrowRight, CheckCircle2, RotateCcw, ShieldCheck, Sparkles, Truck } from 'lucide-react';

export const HomePage: React.FC = () => {
  const { data: config } = useQuery({
    queryKey: storefrontKeys.config(),
    queryFn: storefrontApi.getPublicConfig,
  });

  const { data: productsData } = useQuery({
    queryKey: storefrontKeys.products({ limit: 8 }),
    queryFn: () => storefrontApi.listProducts({ limit: 8 }),
  });

  const { data: categoriesData } = useQuery({
    queryKey: storefrontKeys.categories(),
    queryFn: storefrontApi.listCategories,
  });

  const storeName = config?.store?.name || 'CommerceForge';
  const products = productsData?.results || [];
  const categories = categoriesData?.categories || [];

  return (
    <div className="space-y-16">
      {/* Hero Visual Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 text-white py-20 lg:py-28 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div className="space-y-6 max-w-xl">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-indigo-500/20 border border-indigo-400/30 text-indigo-300 backdrop-blur-md">
              <Sparkles className="w-3.5 h-3.5" />
              New Season Arrival
            </span>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-tight">
              Elevate Your Everyday Essentials.
            </h1>
            <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
              Explore curated premium products tailored for modern lifestyles. Exceptional craftsmanship,
              reliable fast shipping, and 24/7 dedicated support.
            </p>
            <div className="flex flex-wrap gap-4 pt-2">
              <Link
                to="/shop"
                className="px-6 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-sm shadow-lg shadow-indigo-600/30 hover:scale-105 transition-all duration-200 flex items-center gap-2"
              >
                <span>Shop Catalog</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/categories"
                className="px-6 py-3.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-semibold text-sm border border-white/20 backdrop-blur-md transition"
              >
                Browse Categories
              </Link>
            </div>
          </div>

          <div className="relative hidden lg:block">
            <div className="aspect-[4/3] rounded-3xl overflow-hidden shadow-2xl border border-white/10 relative">
              <img
                src="https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=800&auto=format&fit=crop&q=80"
                alt={storeName}
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950/60 to-transparent" />
            </div>
          </div>
        </div>
      </section>

      {/* Trust Badges */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
          <div className="flex items-center gap-3.5">
            <div className="p-3 bg-indigo-50 text-indigo-600 rounded-2xl">
              <Truck className="w-6 h-6" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">Fast Tracked Delivery</h4>
              <p className="text-xs text-slate-500">Live checkpoint milestone tracking</p>
            </div>
          </div>

          <div className="flex items-center gap-3.5">
            <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">Secure Payments</h4>
              <p className="text-xs text-slate-500">Encrypted Stripe, Paystack & COD</p>
            </div>
          </div>

          <div className="flex items-center gap-3.5">
            <div className="p-3 bg-amber-50 text-amber-600 rounded-2xl">
              <RotateCcw className="w-6 h-6" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900">30-Day Easy Returns</h4>
              <p className="text-xs text-slate-500">Hassle-free refund claims process</p>
            </div>
          </div>
        </div>
      </section>

      {/* Featured Categories */}
      {categories.length > 0 && (
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-extrabold text-slate-900 tracking-tight">Shop by Category</h2>
              <p className="text-xs text-slate-500 mt-1">Explore our diverse department catalog</p>
            </div>
            <Link to="/categories" className="text-xs font-bold text-indigo-600 hover:text-indigo-700">
              View all
            </Link>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {categories.slice(0, 4).map((cat) => (
              <Link
                key={cat.id}
                to={`/category/${cat.slug}`}
                className="group p-5 bg-white rounded-2xl border border-slate-100 hover:border-indigo-200 shadow-sm hover:shadow-md transition text-center"
              >
                <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center font-bold text-base mx-auto mb-3 group-hover:scale-110 transition-transform">
                  {cat.name[0]}
                </div>
                <h4 className="text-sm font-bold text-slate-900 group-hover:text-indigo-600 transition">
                  {cat.name}
                </h4>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Featured Catalog Products Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-extrabold text-slate-900 tracking-tight">Featured Products</h2>
            <p className="text-xs text-slate-500 mt-1">Hand-picked top-rated products</p>
          </div>
          <Link to="/shop" className="text-xs font-bold text-indigo-600 hover:text-indigo-700">
            View full catalog
          </Link>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
          {products.slice(0, 8).map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      </section>

      {/* Backend Recommendation Sections Hub (HOME_PAGE: Recently Viewed, Popular) */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <RecommendationCarousel context="HOME_PAGE" limit={4} />
      </section>
    </div>
  );
};
