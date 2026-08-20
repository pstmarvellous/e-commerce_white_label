import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminSupportTicket } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { Modal } from '../components/Modal';
import { Headphones } from 'lucide-react';

export const SupportTicketsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedTicket, setSelectedTicket] = useState<AdminSupportTicket | null>(null);
  const [statusVal, setStatusVal] = useState<'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED'>('IN_PROGRESS');
  const [priorityVal, setPriorityVal] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT'>('MEDIUM');
  const [notes, setNotes] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.supportTickets(),
    queryFn: () => adminApi.listSupportTickets(),
  });

  const tickets: AdminSupportTicket[] = data?.results || (data as any)?.data?.results || [];

  const updateMutation = useMutation({
    mutationFn: ({ id, updates }: { id: string; updates: Partial<AdminSupportTicket> }) =>
      adminApi.updateSupportTicket(id, updates),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.supportTickets() });
      setSelectedTicket(null);
    },
  });

  const handleOpenEdit = (t: AdminSupportTicket) => {
    setSelectedTicket(t);
    setStatusVal(t.status);
    setPriorityVal(t.priority);
    setNotes(t.resolution_notes || '');
  };

  const handleSaveTicket = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTicket) return;
    updateMutation.mutate({
      id: selectedTicket.id,
      updates: {
        status: statusVal,
        priority: priorityVal,
        resolution_notes: notes,
      },
    });
  };

  const columns: Column<AdminSupportTicket>[] = [
    {
      header: 'Ticket #',
      accessor: (t) => (
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded bg-purple-50 text-purple-600">
            <Headphones className="w-3.5 h-3.5" />
          </div>
          <span className="font-mono font-bold text-slate-900">{t.ticket_number}</span>
        </div>
      ),
    },
    {
      header: 'Subject',
      accessor: (t) => (
        <div>
          <span className="font-bold text-slate-800 line-clamp-1">{t.subject}</span>
          <span className="text-xs text-slate-400">{t.customer_email}</span>
        </div>
      ),
    },
    {
      header: 'Priority',
      accessor: (t) => <StatusBadge status={t.priority} />,
    },
    {
      header: 'Status',
      accessor: (t) => <StatusBadge status={t.status} />,
    },
    {
      header: 'Assigned Agent',
      accessor: (t) => t.assigned_to_email || <span className="text-slate-400 italic">Unassigned</span>,
    },
    {
      header: 'Actions',
      accessor: (t) => (
        <button
          onClick={() => handleOpenEdit(t)}
          className="px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold transition"
        >
          Manage
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Customer Support Ticket Queue</h2>
        <p className="text-xs text-slate-500">
          Manage human agent escalations from AI chatbot and customer inquiries
        </p>
      </div>

      <DataTable columns={columns} data={tickets} isLoading={isLoading} emptyMessage="No support tickets in queue." />

      {/* Ticket Management Modal */}
      {selectedTicket && (
        <Modal
          isOpen={!!selectedTicket}
          onClose={() => setSelectedTicket(null)}
          title={`Ticket ${selectedTicket.ticket_number}: ${selectedTicket.subject}`}
          size="md"
        >
          <form onSubmit={handleSaveTicket} className="space-y-4">
            <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 text-xs text-slate-600 space-y-1">
              <p>
                <strong className="text-slate-900">Customer:</strong> {selectedTicket.customer_name} (
                {selectedTicket.customer_email})
              </p>
              <p>
                <strong className="text-slate-900">Description:</strong> {selectedTicket.description}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Ticket Status
                </label>
                <select
                  value={statusVal}
                  onChange={(e) => setStatusVal(e.target.value as any)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="OPEN">Open</option>
                  <option value="IN_PROGRESS">In Progress</option>
                  <option value="RESOLVED">Resolved</option>
                  <option value="CLOSED">Closed</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Priority
                </label>
                <select
                  value={priorityVal}
                  onChange={(e) => setPriorityVal(e.target.value as any)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  <option value="LOW">Low</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="HIGH">High</option>
                  <option value="URGENT">Urgent</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Resolution Notes
              </label>
              <textarea
                rows={3}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Log internal resolution steps or customer follow-up..."
                className="w-full px-3.5 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setSelectedTicket(null)}
                className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={updateMutation.isPending}
                className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition"
              >
                {updateMutation.isPending ? 'Saving...' : 'Update Ticket'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
