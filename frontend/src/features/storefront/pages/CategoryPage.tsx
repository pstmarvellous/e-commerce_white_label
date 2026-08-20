import React from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { ProductCard } from '../components/ProductCard';
import { ChevronRight, FolderTree } from 'lucide-react';

export const CategoryPage: React.FC = () => {
  const { slug } = useParams<{ slug: string }>();

  const { data: categoriesData } = useQuery({
    queryKey: storefrontKeys.categories(),
    queryFn: storefrontApi.listCategories,
  });

  const categories = categoriesData?.categories || [];
  const currentCategory = categories.find((c) => c.slug === slug);

  const { data: productsData, isLoading } = useQuery({
    queryKey: storefrontKeys.products({ category_slug: slug }),
    queryFn: () => storefrontApi.listProducts({ category_slug: slug }),
    enabled: !!slug,
  });

  const products = productsData?.results || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Breadcrumb Hierarchy */}
      <nav className="flex items-center gap-2 text-xs text-slate-500 font-medium">
        <Link to="/" className="hover:text-slate-900">
          Home
        </Link>
        <ChevronRight className="w-3.5 h-3.5" />
        <Link to="/categories" className="hover:text-slate-900">
          Categories
        </Link>
        <ChevronRight className="w-3.5 h-3.5" />
        <span className="font-bold text-slate-900">{currentCategory?.name || slug}</span>
      </nav>

      {/* Category Header */}
      <div className="bg-gradient-to-r from-indigo-900 to-slate-900 rounded-3xl p-8 text-white space-y-2">
        <span className="px-3 py-1 rounded-full text-xs font-semibold bg-white/10 backdrop-blur-md">
          Department
        </span>
        <h1 className="text-3xl font-extrabold tracking-tight">{currentCategory?.name || slug}</h1>
        {currentCategory?.description && (
          <p className="text-xs text-slate-300 max-w-xl">{currentCategory.description}</p>
        )}
      </div>

      {/* Products Grid */}
      {isLoading ? (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-6 animate-pulse">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="aspect-square bg-slate-100 rounded-2xl"></div>
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center text-slate-400">
          <FolderTree className="w-12 h-12 mx-auto mb-3 text-slate-300 stroke-1" />
          <h3 className="text-base font-bold text-slate-800">No products currently in this category</h3>
          <Link to="/shop" className="mt-4 inline-block text-xs font-bold text-indigo-600 hover:text-indigo-700">
            Browse full catalog →
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-6">
          {products.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      )}
    </div>
  );
};
