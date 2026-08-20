import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminShipment } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { MapPin, Plus, Truck } from 'lucide-react';

export const DeliveriesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedShipment, setSelectedShipment] = useState<AdminShipment | null>(null);
  const [eventStatus, setEventStatus] = useState('IN_TRANSIT');
  const [eventLocation, setEventLocation] = useState('');
  const [eventDescription, setEventDescription] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.shipments(),
    queryFn: () => adminApi.listShipments(),
  });

  const shipments: AdminShipment[] = data?.results || (data as any)?.data?.results || [];

  const addEventMutation = useMutation({
    mutationFn: ({ id, s, l, d }: { id: string; s: string; l: string; d: string }) =>
      adminApi.addShipmentCheckpoint(id, { status: s, location: l, description: d }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.shipments() });
      setSelectedShipment(null);
      setEventLocation('');
      setEventDescription('');
    },
  });

  const handleAddEventSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedShipment || !eventLocation.trim() || !eventDescription.trim()) return;
    addEventMutation.mutate({
      id: selectedShipment.id,
      s: eventStatus,
      l: eventLocation,
      d: eventDescription,
    });
  };

  const columns: Column<AdminShipment>[] = [
    {
      header: 'Tracking Number',
      accessor: (s) => (
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600">
            <Truck className="w-4 h-4" />
          </div>
          <div>
            <span className="font-mono font-bold text-slate-900">{s.tracking_number}</span>
            <span className="block text-xs text-slate-400 font-mono">Order: {s.order_number}</span>
          </div>
        </div>
      ),
    },
    {
      header: 'Carrier',
      accessor: (s) => (
        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700 uppercase">
          {s.carrier}
        </span>
      ),
    },
    {
      header: 'Delivery Status',
      accessor: (s) => <StatusBadge status={s.status} />,
    },
    {
      header: 'Actions',
      accessor: (s) => (
        <PermissionGuard permission="orders.update">
          <button
            onClick={() => setSelectedShipment(s)}
            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold text-indigo-600 hover:bg-indigo-50 rounded-lg transition"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Event</span>
          </button>
        </PermissionGuard>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Shipments & Deliveries</h2>
        <p className="text-xs text-slate-500">Track carrier dispatch and log shipment checkpoint milestones</p>
      </div>

      <DataTable columns={columns} data={shipments} isLoading={isLoading} emptyMessage="No shipments created." />

      {/* Add Checkpoint Event Modal */}
      {selectedShipment && (
        <Modal
          isOpen={!!selectedShipment}
          onClose={() => setSelectedShipment(null)}
          title={`Log Delivery Milestone: ${selectedShipment.tracking_number}`}
          size="md"
        >
          <form onSubmit={handleAddEventSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Milestone Status *
              </label>
              <select
                value={eventStatus}
                onChange={(e) => setEventStatus(e.target.value)}
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="IN_TRANSIT">In Transit</option>
                <option value="OUT_FOR_DELIVERY">Out for Delivery</option>
                <option value="DELIVERED">Delivered</option>
                <option value="FAILED_ATTEMPT">Failed Delivery Attempt</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Checkpoint Location *
              </label>
              <input
                type="text"
                required
                value={eventLocation}
                onChange={(e) => setEventLocation(e.target.value)}
                placeholder="e.g. Regional Distribution Hub - Boston, MA"
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Event Description *
              </label>
              <input
                type="text"
                required
                value={eventDescription}
                onChange={(e) => setEventDescription(e.target.value)}
                placeholder="e.g. Package arrived at local carrier distribution facility"
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setSelectedShipment(null)}
                className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={addEventMutation.isPending}
                className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
              >
                {addEventMutation.isPending ? 'Logging...' : 'Log Checkpoint'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
