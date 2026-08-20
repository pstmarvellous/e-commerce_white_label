import React, { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { StatusBadge } from '../../admin/components/StatusBadge';
import { CheckCircle2, Clock, MapPin, Package, Search, Truck } from 'lucide-react';

export const DeliveryTrackingPage: React.FC = () => {
  const { trackingNumber: paramTracking } = useParams<{ trackingNumber: string }>();
  const [inputTracking, setInputTracking] = useState(paramTracking || '');
  const [activeTracking, setActiveTracking] = useState(paramTracking || '');

  const { data, isLoading, error } = useQuery({
    queryKey: storefrontKeys.shipmentTracking(activeTracking),
    queryFn: () => storefrontApi.getShipmentTracking(activeTracking),
    enabled: !!activeTracking,
  });

  const shipment = data?.shipment;

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (inputTracking.trim()) {
      setActiveTracking(inputTracking.trim());
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      <div className="text-center space-y-3">
        <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto shadow-sm">
          <Truck className="w-6 h-6" />
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Delivery Tracking</h1>
        <p className="text-xs text-slate-500">Track your order parcel in real-time across carrier distribution hubs</p>
      </div>

      {/* Tracking Search Input */}
      <form onSubmit={handleSearch} className="max-w-md mx-auto flex items-center gap-2">
        <input
          type="text"
          value={inputTracking}
          onChange={(e) => setInputTracking(e.target.value)}
          placeholder="Enter tracking number (e.g. TRK-...)"
          className="flex-1 px-4 py-3 bg-white border border-slate-200 rounded-2xl text-sm font-mono outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 shadow-sm"
        />
        <button
          type="submit"
          className="px-5 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs rounded-2xl shadow-md shadow-indigo-600/20 transition flex items-center gap-1.5"
        >
          <Search className="w-4 h-4" />
          <span>Track</span>
        </button>
      </form>

      {isLoading && (
        <div className="p-12 text-center text-slate-400 animate-pulse">Querying carrier network...</div>
      )}

      {error && (
        <div className="p-8 bg-white rounded-3xl border border-slate-200 text-center text-slate-500 text-xs">
          No consignment found with tracking number &ldquo;{activeTracking}&rdquo;. Please verify your tracking ID.
        </div>
      )}

      {shipment && (
        <div className="bg-white p-6 sm:p-8 rounded-3xl border border-slate-200/80 shadow-lg space-y-8">
          {/* Header */}
          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-100 pb-6">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Carrier Consignment</span>
              <h2 className="text-2xl font-mono font-bold text-slate-900 mt-0.5">{shipment.tracking_number}</h2>
              <p className="text-xs text-slate-500 mt-1">Carrier: {shipment.carrier} • Order: {shipment.order_number}</p>
            </div>
            <StatusBadge status={shipment.status} className="text-sm px-3.5 py-1" />
          </div>

          {/* Timeline Milestones */}
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-6">Delivery Milestones</h3>
            {shipment.events?.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No checkpoint events logged yet.</p>
            ) : (
              <div className="relative pl-6 space-y-6 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-indigo-100">
                {shipment.events?.map((evt, idx) => (
                  <div key={idx} className="relative">
                    <div className="absolute -left-6 top-0.5 w-4 h-4 rounded-full bg-indigo-600 border-2 border-white shadow-sm flex items-center justify-center">
                      <div className="w-1.5 h-1.5 rounded-full bg-white"></div>
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-xs text-slate-900">{evt.status.replace(/_/g, ' ')}</span>
                        <span className="text-[11px] text-slate-400">{evt.timestamp}</span>
                      </div>
                      <p className="text-xs text-slate-600 mt-0.5">{evt.description}</p>
                      <p className="text-[11px] text-slate-400 font-medium flex items-center gap-1 mt-0.5">
                        <MapPin className="w-3 h-3 text-slate-400" />
                        <span>{evt.location}</span>
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
