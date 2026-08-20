import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminInventoryItem } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { AlertCircle, Edit, Layers } from 'lucide-react';

export const InventoryPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedItem, setSelectedItem] = useState<AdminInventoryItem | null>(null);
  const [delta, setDelta] = useState(0);
  const [reason, setReason] = useState('RESTOCK');
  const [notes, setNotes] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.inventory(),
    queryFn: () => adminApi.listInventory(),
  });

  const inventoryItems: AdminInventoryItem[] = data?.results || (data as any)?.data?.results || [];

  const adjustMutation = useMutation({
    mutationFn: ({ id, d, r, n }: { id: string; d: number; r: string; n?: string }) =>
      adminApi.adjustStock(id, { quantity_delta: d, reason: r, notes: n }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.inventory() });
      setSelectedItem(null);
      setDelta(0);
      setNotes('');
    },
  });

  const handleAdjustSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedItem || delta === 0) return;
    adjustMutation.mutate({
      id: selectedItem.id,
      d: delta,
      r: reason,
      n: notes,
    });
  };

  const columns: Column<AdminInventoryItem>[] = [
    {
      header: 'Item / Variant',
      accessor: (item) => (
        <div>
          <span className="font-bold text-slate-900 line-clamp-1">{item.product_name}</span>
          <span className="text-xs text-slate-500">{item.variant_name || 'Standard Variant'}</span>
        </div>
      ),
    },
    {
      header: 'SKU',
      accessor: (item) => <span className="font-mono text-xs text-slate-600">{item.sku}</span>,
    },
    {
      header: 'Total Qty',
      accessor: (item) => <span className="font-bold text-slate-900">{item.quantity}</span>,
    },
    {
      header: 'Reserved',
      accessor: (item) => (
        <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-amber-50 text-amber-700">
          {item.reserved_quantity}
        </span>
      ),
    },
    {
      header: 'Available',
      accessor: (item) => (
        <span
          className={`px-2 py-0.5 rounded-full text-xs font-bold ${
            item.available_quantity <= item.low_stock_threshold
              ? 'bg-rose-50 text-rose-700'
              : 'bg-emerald-50 text-emerald-700'
          }`}
        >
          {item.available_quantity}
        </span>
      ),
    },
    {
      header: 'Stock Health',
      accessor: (item) =>
        item.is_low_stock || item.available_quantity <= item.low_stock_threshold ? (
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-rose-600">
            <AlertCircle className="w-3.5 h-3.5" />
            <span>Low Stock</span>
          </span>
        ) : (
          <span className="text-xs font-semibold text-emerald-600">Optimal</span>
        ),
    },
    {
      header: 'Actions',
      accessor: (item) => (
        <PermissionGuard permission="inventory.update">
          <button
            onClick={() => setSelectedItem(item)}
            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold text-indigo-600 hover:bg-indigo-50 rounded-lg transition"
          >
            <Edit className="w-3.5 h-3.5" />
            <span>Adjust</span>
          </button>
        </PermissionGuard>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Inventory Management</h2>
          <p className="text-xs text-slate-500">Monitor warehouse stock, active reservations, and thresholds</p>
        </div>
      </div>

      <DataTable columns={columns} data={inventoryItems} isLoading={isLoading} emptyMessage="No inventory records." />

      {/* Adjust Stock Modal */}
      {selectedItem && (
        <Modal
          isOpen={!!selectedItem}
          onClose={() => setSelectedItem(null)}
          title={`Adjust Stock: ${selectedItem.sku}`}
          size="md"
        >
          <form onSubmit={handleAdjustSubmit} className="space-y-4">
            <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 text-xs text-slate-600 space-y-1">
              <p>
                <strong className="text-slate-900">Product:</strong> {selectedItem.product_name}
              </p>
              <p>
                <strong className="text-slate-900">Current Total:</strong> {selectedItem.quantity} units |{' '}
                <strong className="text-slate-900">Available:</strong> {selectedItem.available_quantity} units
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Quantity Delta (Positive for restock, Negative for shrinkage) *
              </label>
              <input
                type="number"
                required
                value={delta}
                onChange={(e) => setDelta(parseInt(e.target.value) || 0)}
                placeholder="+50 or -5"
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Adjustment Reason *
              </label>
              <select
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="RESTOCK">Supplier Restock</option>
                <option value="RETURN_RESTOCK">Customer Return Restock</option>
                <option value="DAMAGED">Damaged / Defective Discard</option>
                <option value="SHRINKAGE">Physical Audit Shrinkage</option>
                <option value="CORRECTION">Manual Inventory Correction</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Audit Notes (Optional)
              </label>
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="PO number or inspection notes"
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setSelectedItem(null)}
                className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={adjustMutation.isPending || delta === 0}
                className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition disabled:opacity-50"
              >
                {adjustMutation.isPending ? 'Saving...' : 'Apply Stock Adjustment'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
