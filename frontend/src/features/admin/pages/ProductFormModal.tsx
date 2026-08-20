import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { Modal } from '../components/Modal';
import { zodResolver } from '../components/ZodResolver';
import { Plus, Trash2 } from 'lucide-react';

const productSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  sku: z.string().min(2, 'SKU must be at least 2 characters'),
  category_id: z.string().min(1, 'Please select a category'),
  base_price: z.coerce.number().positive('Price must be greater than zero'),
  short_description: z.string().optional(),
  description: z.string().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']),
});

type ProductFormData = z.infer<typeof productSchema>;

interface VariantDraft {
  sku: string;
  base_price: number;
  attribute_value_ids: string[];
}

interface ProductFormModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ProductFormModal: React.FC<ProductFormModalProps> = ({ isOpen, onClose }) => {
  const queryClient = useQueryClient();
  const [variants, setVariants] = useState<VariantDraft[]>([]);

  // Fetch Categories
  const { data: catData } = useQuery({
    queryKey: adminKeys.categories(),
    queryFn: adminApi.listCategories,
  });

  // Fetch Generic Attributes & Values (Size/Color OR RAM/Storage)
  const { data: attrData } = useQuery({
    queryKey: adminKeys.attributes(),
    queryFn: adminApi.listAttributes,
  });

  const categories = catData?.categories || [];
  const attributes = attrData?.attributes || [];

  const {
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors },
  } = useForm<ProductFormData>({
    resolver: zodResolver(productSchema),
    defaultValues: {
      status: 'ACTIVE',
      base_price: 19.99,
    },
  });

  const createProductMutation = useMutation({
    mutationFn: async (data: ProductFormData) => {
      const prodRes = await adminApi.createProduct(data);
      const productId = prodRes.product.id;

      // Create Variants if added
      for (const v of variants) {
        if (v.attribute_value_ids.length > 0) {
          await adminApi.createProductVariant(productId, {
            sku: v.sku,
            base_price: v.base_price,
            attribute_value_ids: v.attribute_value_ids,
          });
        }
      }
      return prodRes;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.products() });
      reset();
      setVariants([]);
      onClose();
    },
  });

  const addVariantRow = () => {
    const parentSku = watch('sku') || 'VAR';
    const parentPrice = watch('base_price') || 0;
    setVariants((prev) => [
      ...prev,
      {
        sku: `${parentSku}-${prev.length + 1}`,
        base_price: parentPrice,
        attribute_value_ids: [],
      },
    ]);
  };

  const removeVariantRow = (index: number) => {
    setVariants((prev) => prev.filter((_, i) => i !== index));
  };

  const updateVariantAttribute = (vIndex: number, valId: string) => {
    setVariants((prev) => {
      const next = [...prev];
      const current = next[vIndex];
      const exists = current.attribute_value_ids.includes(valId);
      next[vIndex] = {
        ...current,
        attribute_value_ids: exists
          ? current.attribute_value_ids.filter((id) => id !== valId)
          : [...current.attribute_value_ids, valId],
      };
      return next;
    });
  };

  const onSubmit = (data: ProductFormData) => {
    createProductMutation.mutate(data);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Create New Product" size="xl">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Product Name *
            </label>
            <input
              {...register('name')}
              type="text"
              placeholder="e.g. Wireless Ergonomic Mouse"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
            {errors.name && <p className="text-xs text-rose-500 mt-1">{errors.name.message}</p>}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Master SKU *
            </label>
            <input
              {...register('sku')}
              type="text"
              placeholder="e.g. WEM-01"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none font-mono"
            />
            {errors.sku && <p className="text-xs text-rose-500 mt-1">{errors.sku.message}</p>}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Category *
            </label>
            <select
              {...register('category_id')}
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none bg-white"
            >
              <option value="">Select Category</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            {errors.category_id && (
              <p className="text-xs text-rose-500 mt-1">{errors.category_id.message}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Base Price ($) *
            </label>
            <input
              {...register('base_price')}
              type="number"
              step="0.01"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
            {errors.base_price && (
              <p className="text-xs text-rose-500 mt-1">{errors.base_price.message}</p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Status *
            </label>
            <select
              {...register('status')}
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none bg-white"
            >
              <option value="ACTIVE">ACTIVE</option>
              <option value="DRAFT">DRAFT</option>
              <option value="ARCHIVED">ARCHIVED</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
            Short Description
          </label>
          <input
            {...register('short_description')}
            type="text"
            placeholder="Brief overview highlight"
            className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>

        {/* Dynamic Generic Variants Section */}
        <div className="border-t border-slate-200 pt-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900">Product Variants (Optional)</h4>
              <p className="text-xs text-slate-500">
                Configure generic attribute combinations (e.g. Size, Color, RAM, Storage).
              </p>
            </div>
            <button
              type="button"
              onClick={addVariantRow}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 rounded-lg text-xs font-semibold transition"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Add Variant</span>
            </button>
          </div>

          {variants.length > 0 && (
            <div className="space-y-3 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
              {variants.map((v, vIdx) => (
                <div key={vIdx} className="bg-white p-3 rounded-lg border border-slate-200 shadow-sm space-y-3">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex-1 grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-[10px] font-bold text-slate-500 uppercase">
                          Variant SKU
                        </label>
                        <input
                          type="text"
                          value={v.sku}
                          onChange={(e) => {
                            const val = e.target.value;
                            setVariants((prev) => {
                              const next = [...prev];
                              next[vIdx].sku = val;
                              return next;
                            });
                          }}
                          className="w-full px-2.5 py-1.5 border border-slate-300 rounded text-xs font-mono"
                        />
                      </div>
                      <div>
                        <label className="text-[10px] font-bold text-slate-500 uppercase">
                          Price ($)
                        </label>
                        <input
                          type="number"
                          step="0.01"
                          value={v.base_price}
                          onChange={(e) => {
                            const val = parseFloat(e.target.value) || 0;
                            setVariants((prev) => {
                              const next = [...prev];
                              next[vIdx].base_price = val;
                              return next;
                            });
                          }}
                          className="w-full px-2.5 py-1.5 border border-slate-300 rounded text-xs"
                        />
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeVariantRow(vIdx)}
                      className="p-1.5 text-slate-400 hover:text-rose-600 rounded"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>

                  {/* Generic Attributes Pill Selectors */}
                  <div>
                    <label className="block text-[10px] font-bold text-slate-500 uppercase mb-1">
                      Select Attribute Values
                    </label>
                    <div className="flex flex-wrap gap-1.5">
                      {attributes.flatMap((attr) =>
                        attr.values.map((val) => {
                          const isSelected = v.attribute_value_ids.includes(val.id);
                          return (
                            <button
                              key={val.id}
                              type="button"
                              onClick={() => updateVariantAttribute(vIdx, val.id)}
                              className={`px-2.5 py-1 rounded-full text-xs font-medium border transition ${
                                isSelected
                                  ? 'bg-indigo-600 text-white border-indigo-600'
                                  : 'bg-white text-slate-600 border-slate-200 hover:border-indigo-300'
                              }`}
                            >
                              {attr.name}: {val.value}
                            </button>
                          );
                        })
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Submit Actions */}
        <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={createProductMutation.isPending}
            className="px-5 py-2 text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-sm transition disabled:opacity-50"
          >
            {createProductMutation.isPending ? 'Saving...' : 'Create Product'}
          </button>
        </div>
      </form>
    </Modal>
  );
};
