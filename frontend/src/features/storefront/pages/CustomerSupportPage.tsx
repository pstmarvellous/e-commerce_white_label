import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { HelpCircle, Mail, MessageSquare, Phone, RotateCcw, ShieldCheck, Truck } from 'lucide-react';

export const CustomerSupportPage: React.FC = () => {
  const { data: config } = useQuery({
    queryKey: storefrontKeys.config(),
    queryFn: storefrontApi.getPublicConfig,
  });

  const store = config?.store;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
      <div className="text-center space-y-3">
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight">
          Customer Support & Help Center
        </h1>
        <p className="text-sm text-slate-500 max-w-md mx-auto">
          We&rsquo;re here to assist with orders, tracking, refunds, and catalog inquiries 24/7.
        </p>
      </div>

      {/* Direct Contact Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm text-center space-y-2">
          <div className="p-3 bg-indigo-50 text-indigo-600 rounded-2xl w-fit mx-auto">
            <Mail className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm">Email Support</h3>
          <p className="text-xs text-slate-500">{store?.support_email || 'support@commerceforge.local'}</p>
        </div>

        <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm text-center space-y-2">
          <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl w-fit mx-auto">
            <Phone className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm">Phone Line</h3>
          <p className="text-xs text-slate-500">{store?.support_phone || '+1 (800) 555-0199'}</p>
        </div>

        <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm text-center space-y-2">
          <div className="p-3 bg-purple-50 text-purple-600 rounded-2xl w-fit mx-auto">
            <MessageSquare className="w-5 h-5" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm">WhatsApp Care</h3>
          <p className="text-xs text-slate-500">{store?.whatsapp_number || '+1 555-0199'}</p>
        </div>
      </div>

      {/* FAQ & Policy Accordion Preview */}
      <div className="bg-white p-8 rounded-3xl border border-slate-200/80 shadow-sm space-y-6">
        <h2 className="text-lg font-bold text-slate-900">Frequently Asked Questions</h2>

        <div className="space-y-4 text-xs text-slate-600 divide-y divide-slate-100">
          <div className="pt-3">
            <h4 className="font-bold text-slate-900 text-sm mb-1">How fast is shipping?</h4>
            <p>
              Standard shipping takes 3-5 business days. Express shipping delivers within 1-2 business days with
              live tracking.
            </p>
          </div>

          <div className="pt-3">
            <h4 className="font-bold text-slate-900 text-sm mb-1">What is your refund policy?</h4>
            <p>
              We offer a 30-day money-back return window for eligible, undamaged items. Submit a claim directly from
              your order history page.
            </p>
          </div>

          <div className="pt-3">
            <h4 className="font-bold text-slate-900 text-sm mb-1">How can I track my shipment?</h4>
            <p>
              You can track your order using the tracking number sent in your confirmation email or by visiting the
              Delivery Tracking page.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
