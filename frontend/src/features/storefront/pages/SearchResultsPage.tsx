import React from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { ProductCard } from '../components/ProductCard';
import { Search } from 'lucide-react';

export const SearchResultsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const query = searchParams.get('q') || '';

  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.products({ search: query }),
    queryFn: () => storefrontApi.listProducts({ search: query }),
    enabled: !!query,
  });

  const products = data?.results || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">
          Search Results for &ldquo;<span className="text-indigo-600">{query}</span>&rdquo;
        </h1>
        <p className="text-xs text-slate-500 mt-1">
          {isLoading ? 'Searching catalog...' : `${products.length} products found`}
        </p>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-6 animate-pulse">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="aspect-square bg-slate-100 rounded-2xl"></div>
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="bg-white rounded-3xl border border-slate-200 p-16 text-center text-slate-400 space-y-3">
          <Search className="w-12 h-12 mx-auto text-slate-300 stroke-1" />
          <h3 className="text-base font-bold text-slate-800">No results found for &ldquo;{query}&rdquo;</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            Check your spelling or try broader search terms like &lsquo;shirt&rsquo;, &lsquo;keyboard&rsquo;, or &lsquo;jacket&rsquo;.
          </p>
          <Link
            to="/shop"
            className="inline-flex items-center px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-sm transition"
          >
            Explore Catalog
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
