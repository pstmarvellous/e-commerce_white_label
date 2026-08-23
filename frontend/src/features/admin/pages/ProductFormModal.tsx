import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { Modal } from '../components/Modal';
import { zodResolver } from '../components/ZodResolver';
import { ImagePlus, Plus, Star, Trash2, UploadCloud, X } from 'lucide-react';

const productSchema = z.object({
  name: z.string().min(2, 'Name must be at least 2 characters'),
  sku: z.string().min(2, 'SKU must be at least 2 characters'),
  category_id: z.string().min(1, 'Please select a category'),
  base_price: z.coerce.number().positive('Price must be greater than zero'),
  sale_price: z.preprocess(
    (val) => (val === '' || val === undefined || val === null ? null : val),
    z.coerce.number().positive('Sale price must be greater than zero').nullable().optional()
  ),
  short_description: z.string().optional(),
  description: z.string().optional(),
  brand: z.string().optional(),
  status: z.enum(['DRAFT', 'ACTIVE', 'ARCHIVED']),
  is_featured: z.boolean().optional(),
});

type ProductFormData = z.infer<typeof productSchema>;

interface VariantDraft {
  sku: string;
  base_price: number;
  attribute_value_ids: string[];
}

interface ImageFileDraft {
  file: File;
  previewUrl: string;
  altText: string;
  isPrimary: boolean;
}

interface ProductFormModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const ProductFormModal: React.FC<ProductFormModalProps> = ({ isOpen, onClose }) => {
  const queryClient = useQueryClient();
  const [variants, setVariants] = useState<VariantDraft[]>([]);
  const [imageFiles, setImageFiles] = useState<ImageFileDraft[]>([]);
  const [submitError, setSubmitError] = useState<string>('');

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
      is_featured: false,
    },
  });

  const handleImageSelection = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const selected = Array.from(e.target.files);

    const newDrafts: ImageFileDraft[] = selected.map((file, idx) => ({
      file,
      previewUrl: URL.createObjectURL(file),
      altText: file.name.replace(/\.[^/.]+$/, ''),
      isPrimary: imageFiles.length === 0 && idx === 0,
    }));

    setImageFiles((prev) => [...prev, ...newDrafts]);
    e.target.value = '';
  };

  const removeImage = (index: number) => {
    setImageFiles((prev) => {
      const target = prev[index];
      if (target?.previewUrl) URL.revokeObjectURL(target.previewUrl);
      const filtered = prev.filter((_, i) => i !== index);
      if (target?.isPrimary && filtered.length > 0) {
        filtered[0].isPrimary = true;
      }
      return filtered;
    });
  };

  const setPrimaryImage = (index: number) => {
    setImageFiles((prev) =>
      prev.map((img, i) => ({
        ...img,
        isPrimary: i === index,
      }))
    );
  };

  const createProductMutation = useMutation({
    mutationFn: async (data: ProductFormData) => {
      setSubmitError('');
      // 1. Create Base Product
      const prodRes: any = await adminApi.createProduct(data);
      const product = prodRes?.data || prodRes?.product || prodRes;
      const productId = product?.id;

      if (!productId) {
        throw new Error('Product created, but ID was not returned by server.');
      }

      // 2. Upload Product Images (if selected)
      for (let i = 0; i < imageFiles.length; i++) {
        const img = imageFiles[i];
        const formData = new FormData();
        formData.append('image', img.file);
        formData.append('alt_text', img.altText || data.name);
        formData.append('position', String(i));
        formData.append('is_primary', String(img.isPrimary));

        await adminApi.uploadProductImage(productId, formData);
      }

      // 3. Create Variants (if configured)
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
      imageFiles.forEach((img) => URL.revokeObjectURL(img.previewUrl));
      setImageFiles([]);
      setVariants([]);
      reset();
      onClose();
    },
    onError: (err: any) => {
      setSubmitError(err?.message || 'Failed to create product. Please review the inputs.');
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

  const handleClose = () => {
    imageFiles.forEach((img) => URL.revokeObjectURL(img.previewUrl));
    setImageFiles([]);
    setVariants([]);
    setSubmitError('');
    reset();
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Create New Product" size="xl">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {submitError && (
          <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs font-semibold text-rose-600">
            {submitError}
          </div>
        )}

        {/* Basic Information */}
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
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none bg-white font-medium"
            >
              <option value="ACTIVE">ACTIVE (Published)</option>
              <option value="DRAFT">DRAFT (Hidden)</option>
              <option value="ARCHIVED">ARCHIVED</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Brand / Manufacturer
            </label>
            <input
              {...register('brand')}
              type="text"
              placeholder="e.g. ApexTech"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Short Highlight Description
            </label>
            <input
              {...register('short_description')}
              type="text"
              placeholder="Brief overview tagline"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
            Detailed Description
          </label>
          <textarea
            {...register('description')}
            rows={3}
            placeholder="Full product overview, features, specifications..."
            className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>

        {/* Product Images Upload Section */}
        <div className="border-t border-slate-200 pt-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h4 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <ImagePlus className="w-4 h-4 text-indigo-600" />
                Product Pictures
              </h4>
              <p className="text-xs text-slate-500">
                Upload images for the storefront catalog. Star a picture to set it as the primary thumbnail.
              </p>
            </div>
            <label className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 rounded-lg text-xs font-semibold cursor-pointer transition">
              <UploadCloud className="w-4 h-4" />
              <span>Choose Images</span>
              <input
                type="file"
                multiple
                accept="image/png, image/jpeg, image/webp, image/gif"
                onChange={handleImageSelection}
                className="hidden"
              />
            </label>
          </div>

          {imageFiles.length > 0 ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
              {imageFiles.map((img, idx) => (
                <div
                  key={idx}
                  className={`relative group rounded-xl overflow-hidden border-2 bg-white shadow-sm transition ${
                    img.isPrimary ? 'border-indigo-600 ring-2 ring-indigo-600/20' : 'border-slate-200'
                  }`}
                >
                  <img
                    src={img.previewUrl}
                    alt={img.altText}
                    className="w-full h-28 object-cover object-center"
                  />
                  <div className="absolute top-1.5 left-1.5">
                    {img.isPrimary ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-600 text-white shadow">
                        <Star className="w-3 h-3 fill-current" /> Primary
                      </span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setPrimaryImage(idx)}
                        className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-slate-900/60 hover:bg-indigo-600 text-white backdrop-blur-sm transition"
                      >
                        Set Primary
                      </button>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => removeImage(idx)}
                    className="absolute top-1.5 right-1.5 p-1 rounded-full bg-slate-900/60 hover:bg-rose-600 text-white transition"
                    title="Remove Image"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                  <div className="p-1.5 text-[10px] text-slate-500 truncate px-2 text-center bg-slate-50/90">
                    {img.file.name}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-6 border-2 border-dashed border-slate-200 rounded-xl text-center bg-slate-50/50">
              <UploadCloud className="w-8 h-8 text-slate-400 mx-auto mb-1.5" />
              <p className="text-xs text-slate-500 font-medium">No images selected yet.</p>
              <p className="text-[11px] text-slate-400">Supported formats: PNG, JPG, JPEG, WEBP</p>
            </div>
          )}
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
            onClick={handleClose}
            className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={createProductMutation.isPending}
            className="px-5 py-2 text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-sm transition disabled:opacity-50 flex items-center gap-2"
          >
            {createProductMutation.isPending ? 'Saving & Uploading...' : 'Create Product'}
          </button>
        </div>
      </form>
    </Modal>
  );
};
