import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminStoreSettings } from '../types';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Check, Palette, Settings, Sliders } from 'lucide-react';

export const StoreSettingsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [saveSuccess, setSaveSuccess] = useState(false);

  const { data: config, isLoading } = useQuery({
    queryKey: adminKeys.storeSettings(),
    queryFn: adminApi.getStoreSettings,
  });

  const [formState, setFormState] = useState<Partial<AdminStoreSettings>>({});

  useEffect(() => {
    if (config) {
      setFormState(config);
    }
  }, [config]);

  const updateMutation = useMutation({
    mutationFn: (updated: Partial<AdminStoreSettings>) => adminApi.updateStoreSettings(updated),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.storeSettings() });
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    updateMutation.mutate(formState);
  };

  if (isLoading) {
    return <div className="p-8 text-center text-slate-400">Loading store settings...</div>;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-8 max-w-4xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-900">White-Label Store Configuration</h2>
          <p className="text-xs text-slate-500">
            Customize store identity, brand colors, typography, payment providers, and feature flags
          </p>
        </div>

        <PermissionGuard permission="settings.manage">
          <button
            type="submit"
            disabled={updateMutation.isPending}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-sm transition disabled:opacity-50"
          >
            {saveSuccess ? <Check className="w-4 h-4 text-emerald-300" /> : null}
            <span>{updateMutation.isPending ? 'Saving...' : saveSuccess ? 'Saved!' : 'Save Changes'}</span>
          </button>
        </PermissionGuard>
      </div>

      {/* Basic Store Identity */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Settings className="w-4 h-4 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">Store Profile</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Store Name
            </label>
            <input
              type="text"
              value={formState.store?.name || ''}
              onChange={(e) =>
                setFormState((prev) => ({
                  ...prev,
                  store: { ...prev.store!, name: e.target.value },
                }))
              }
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Support Email
            </label>
            <input
              type="email"
              value={formState.store?.support_email || ''}
              onChange={(e) =>
                setFormState((prev) => ({
                  ...prev,
                  store: { ...prev.store!, support_email: e.target.value },
                }))
              }
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        </div>
      </div>

      {/* Brand Theme & Visual Colors */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Palette className="w-4 h-4 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">Brand Theme & Typography</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Primary Brand Color
            </label>
            <div className="flex items-center gap-2">
              <input
                type="color"
                value={formState.branding?.primary_color || '#4F46E5'}
                onChange={(e) =>
                  setFormState((prev) => ({
                    ...prev,
                    branding: { ...prev.branding!, primary_color: e.target.value },
                  }))
                }
                className="w-9 h-9 rounded-lg cursor-pointer border border-slate-300"
              />
              <input
                type="text"
                value={formState.branding?.primary_color || '#4F46E5'}
                onChange={(e) =>
                  setFormState((prev) => ({
                    ...prev,
                    branding: { ...prev.branding!, primary_color: e.target.value },
                  }))
                }
                className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-xs font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Font Family
            </label>
            <input
              type="text"
              value={formState.branding?.font_family || 'Inter, sans-serif'}
              onChange={(e) =>
                setFormState((prev) => ({
                  ...prev,
                  branding: { ...prev.branding!, font_family: e.target.value },
                }))
              }
              className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none"
            />
          </div>
        </div>
      </div>

      {/* Feature Flags & Toggles */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Sliders className="w-4 h-4 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">Feature Switches & Payment Gateways</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            { key: 'stripe_enabled', label: 'Stripe Payment Gateway' },
            { key: 'paystack_enabled', label: 'Paystack Payment Gateway' },
            { key: 'cash_on_delivery_enabled', label: 'Cash on Delivery (COD)' },
            { key: 'refund_enabled', label: 'Customer Refund Portal' },
            { key: 'chatbot_enabled', label: 'AI Customer Care Chatbot' },
            { key: 'recommendations_enabled', label: 'Recommendation Engine' },
          ].map((item) => (
            <label
              key={item.key}
              className="flex items-center justify-between p-3 rounded-xl border border-slate-200 hover:bg-slate-50 cursor-pointer transition"
            >
              <span className="text-sm font-medium text-slate-800">{item.label}</span>
              <input
                type="checkbox"
                checked={!!(formState.features as any)?.[item.key]}
                onChange={(e) =>
                  setFormState((prev) => ({
                    ...prev,
                    features: { ...prev.features!, [item.key]: e.target.checked },
                  }))
                }
                className="w-4 h-4 text-indigo-600 rounded focus:ring-indigo-500"
              />
            </label>
          ))}
        </div>
      </div>
    </form>
  );
};
