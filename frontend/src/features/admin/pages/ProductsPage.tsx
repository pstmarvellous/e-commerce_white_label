import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminProduct } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { ProductFormModal } from './ProductFormModal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Plus, Search } from 'lucide-react';

export const ProductsPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.products({ search, page: currentPage }),
    queryFn: () => adminApi.listProducts({ search, page: currentPage }),
  });

  const products: AdminProduct[] = data?.results || (data as any)?.data?.results || [];
  const totalCount = data?.count ?? (data as any)?.data?.count ?? products.length;

  const columns: Column<AdminProduct>[] = [
    {
      header: 'Product',
      accessor: (p) => (
        <div>
          <span className="font-bold text-slate-900 line-clamp-1">{p.name}</span>
          <span className="text-xs text-slate-400 font-mono">SKU: {p.sku}</span>
        </div>
      ),
    },
    {
      header: 'Category',
      accessor: (p) => p.category?.name || 'Uncategorized',
    },
    {
      header: 'Base Price',
      accessor: (p) => <span className="font-semibold">${parseFloat(String(p.base_price)).toFixed(2)}</span>,
    },
    {
      header: 'Variants',
      accessor: (p) => (
        <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">
          {p.variants?.length ?? p.variants_count ?? 0} variants
        </span>
      ),
    },
    {
      header: 'Status',
      accessor: (p) => <StatusBadge status={p.status} />,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setCurrentPage(1);
            }}
            placeholder="Search products by name or SKU..."
            className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 transition"
          />
        </div>

        <PermissionGuard permission="products.create">
          <button
            onClick={() => setIsModalOpen(true)}
            className="inline-flex items-center justify-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-sm transition"
          >
            <Plus className="w-4 h-4" />
            <span>Add Product</span>
          </button>
        </PermissionGuard>
      </div>

      {/* Products Table */}
      <DataTable
        columns={columns}
        data={products}
        isLoading={isLoading}
        totalCount={totalCount}
        currentPage={currentPage}
        pageSize={10}
        onPageChange={setCurrentPage}
        emptyMessage="No products match your search."
      />

      {/* Create Product Modal with Generic Attribute Builder */}
      <ProductFormModal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} />
    </div>
  );
};
