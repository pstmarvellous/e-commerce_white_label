import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminAttribute } from '../types';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Plus, Sliders, Tag } from 'lucide-react';

export const AttributesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [isAttrModalOpen, setIsAttrModalOpen] = useState(false);
  const [isValueModalOpen, setIsValueModalOpen] = useState(false);
  const [selectedAttrId, setSelectedAttrId] = useState<string | null>(null);

  const [attrName, setAttrName] = useState('');
  const [attrCode, setAttrCode] = useState('');
  const [valueText, setValueText] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.attributes(),
    queryFn: adminApi.listAttributes,
  });

  const attributes: AdminAttribute[] = data?.attributes || [];

  const createAttributeMutation = useMutation({
    mutationFn: (data: { name: string; code: string }) => adminApi.createAttribute(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.attributes() });
      setAttrName('');
      setAttrCode('');
      setIsAttrModalOpen(false);
    },
  });

  const createValueMutation = useMutation({
    mutationFn: ({ attrId, val }: { attrId: string; val: string }) =>
      adminApi.createAttributeValue(attrId, { value: val }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.attributes() });
      setValueText('');
      setIsValueModalOpen(false);
    },
  });

  const handleCreateAttr = (e: React.FormEvent) => {
    e.preventDefault();
    if (!attrName.trim() || !attrCode.trim()) return;
    createAttributeMutation.mutate({ name: attrName, code: attrCode });
  };

  const handleCreateValue = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAttrId || !valueText.trim()) return;
    createValueMutation.mutate({ attrId: selectedAttrId, val: valueText });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">Generic Attributes & Specifications</h2>
          <p className="text-xs text-slate-500">
            Define arbitrary variant attributes (Clothing: Size, Color / Electronics: RAM, Storage, etc.)
          </p>
        </div>

        <PermissionGuard permission="products.create">
          <button
            onClick={() => setIsAttrModalOpen(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-sm transition"
          >
            <Plus className="w-4 h-4" />
            <span>Create Attribute</span>
          </button>
        </PermissionGuard>
      </div>

      {/* Attributes Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-44 bg-white rounded-2xl border border-slate-200 p-5"></div>
          ))}
        </div>
      ) : attributes.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-400">
          <Sliders className="w-12 h-12 mx-auto mb-2 text-slate-300 stroke-1" />
          <p className="text-sm font-medium">No attributes created yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {attributes.map((attr) => (
            <div
              key={attr.id}
              className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-sm hover:shadow-md transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600">
                      <Tag className="w-4 h-4" />
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-slate-900">{attr.name}</h4>
                      <span className="text-[11px] font-mono text-slate-400">code: {attr.code}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => {
                      setSelectedAttrId(attr.id);
                      setIsValueModalOpen(true);
                    }}
                    className="p-1.5 text-indigo-600 hover:bg-indigo-50 rounded-lg text-xs font-semibold flex items-center gap-1 transition"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    <span>Add Value</span>
                  </button>
                </div>

                {/* Values Pills */}
                <div className="flex flex-wrap gap-1.5 mt-4">
                  {attr.values?.length === 0 ? (
                    <span className="text-xs text-slate-400 italic">No values configured</span>
                  ) : (
                    attr.values?.map((val) => (
                      <span
                        key={val.id}
                        className="px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200"
                      >
                        {val.value}
                      </span>
                    ))
                  )}
                </div>
              </div>

              <p className="text-[11px] text-slate-400 mt-4 pt-3 border-t border-slate-100">
                {attr.values?.length || 0} available values
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Create Attribute Modal */}
      <Modal isOpen={isAttrModalOpen} onClose={() => setIsAttrModalOpen(false)} title="Create Attribute" size="md">
        <form onSubmit={handleCreateAttr} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Attribute Name *
            </label>
            <input
              type="text"
              required
              value={attrName}
              onChange={(e) => setAttrName(e.target.value)}
              placeholder="e.g. Memory / RAM, Screen Size, Material"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Attribute Code (Slug) *
            </label>
            <input
              type="text"
              required
              value={attrCode}
              onChange={(e) => setAttrCode(e.target.value)}
              placeholder="e.g. ram, screen_size, material"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm font-mono outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
            <button
              type="button"
              onClick={() => setIsAttrModalOpen(false)}
              className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createAttributeMutation.isPending}
              className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
            >
              {createAttributeMutation.isPending ? 'Creating...' : 'Create Attribute'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Create Attribute Value Modal */}
      <Modal isOpen={isValueModalOpen} onClose={() => setIsValueModalOpen(false)} title="Add Value to Attribute" size="sm">
        <form onSubmit={handleCreateValue} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Value Label *
            </label>
            <input
              type="text"
              required
              value={valueText}
              onChange={(e) => setValueText(e.target.value)}
              placeholder="e.g. 16GB, 15.6 Inch, 100% Cotton, XL"
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
            <button
              type="button"
              onClick={() => setIsValueModalOpen(false)}
              className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createValueMutation.isPending}
              className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
            >
              {createValueMutation.isPending ? 'Adding...' : 'Add Value'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
