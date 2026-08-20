import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { AdminRefundRequest } from '../types';
import { DataTable, Column } from '../components/DataTable';
import { StatusBadge } from '../components/StatusBadge';
import { Modal } from '../components/Modal';
import { PermissionGuard } from '../auth/PermissionGuard';
import { Check, Clock, X } from 'lucide-react';

export const RefundsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [rejectingRefund, setRejectingRefund] = useState<AdminRefundRequest | null>(null);
  const [rejectionReason, setRejectionReason] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.refunds(),
    queryFn: () => adminApi.listRefundRequests(),
  });

  const refunds: AdminRefundRequest[] = data?.results || (data as any)?.data?.results || [];

  const reviewMutation = useMutation({
    mutationFn: (id: string) => adminApi.reviewRefund(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: adminKeys.refunds() }),
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => adminApi.approveRefund(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: adminKeys.refunds() }),
  });

  const rejectMutation = useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      adminApi.rejectRefund(id, { rejection_reason: reason }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.refunds() });
      setRejectingRefund(null);
      setRejectionReason('');
    },
  });

  const columns: Column<AdminRefundRequest>[] = [
    {
      header: 'Order #',
      accessor: (r) => <span className="font-mono font-bold text-slate-900">{r.order_number}</span>,
    },
    {
      header: 'Customer',
      accessor: (r) => r.customer_email,
    },
    {
      header: 'Requested Amount',
      accessor: (r) => <span className="font-bold">${parseFloat(String(r.requested_amount)).toFixed(2)}</span>,
    },
    {
      header: 'Reason',
      accessor: (r) => <span className="text-xs text-slate-600 line-clamp-1">{r.reason}</span>,
    },
    {
      header: 'Status',
      accessor: (r) => <StatusBadge status={r.status} />,
    },
    {
      header: 'Actions',
      accessor: (r) => (
        <PermissionGuard permission="refunds.approve">
          <div className="flex items-center gap-1.5">
            {r.status === 'REQUESTED' && (
              <button
                onClick={() => reviewMutation.mutate(r.id)}
                className="p-1 text-blue-600 hover:bg-blue-50 rounded"
                title="Mark Under Review"
              >
                <Clock className="w-4 h-4" />
              </button>
            )}

            {['REQUESTED', 'UNDER_REVIEW'].includes(r.status) && (
              <>
                <button
                  onClick={() => approveMutation.mutate(r.id)}
                  disabled={approveMutation.isPending}
                  className="p-1 text-emerald-600 hover:bg-emerald-50 rounded"
                  title="Approve & Disburse Gateway Refund"
                >
                  <Check className="w-4 h-4" />
                </button>
                <button
                  onClick={() => setRejectingRefund(r)}
                  className="p-1 text-rose-600 hover:bg-rose-50 rounded"
                  title="Reject Claim"
                >
                  <X className="w-4 h-4" />
                </button>
              </>
            )}
          </div>
        </PermissionGuard>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-base font-bold text-slate-900">Refund Claims & Returns</h2>
        <p className="text-xs text-slate-500">
          Review customer refund requests and trigger authoritative payment gateway disbursements
        </p>
      </div>

      <DataTable columns={columns} data={refunds} isLoading={isLoading} emptyMessage="No refund requests found." />

      {/* Reject Modal */}
      {rejectingRefund && (
        <Modal
          isOpen={!!rejectingRefund}
          onClose={() => setRejectingRefund(null)}
          title={`Reject Refund Request: ${rejectingRefund.order_number}`}
          size="sm"
        >
          <div className="space-y-4">
            <p className="text-xs text-slate-600">
              Provide an explanation reason to send to <strong>{rejectingRefund.customer_email}</strong>.
            </p>
            <textarea
              required
              rows={3}
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              placeholder="e.g. Return request is outside the 30-day return window..."
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-rose-500"
            />
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setRejectingRefund(null)}
                className="px-3 py-1.5 text-xs text-slate-700 bg-white border rounded-lg"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() =>
                  rejectMutation.mutate({
                    id: rejectingRefund.id,
                    reason: rejectionReason,
                  })
                }
                disabled={!rejectionReason.trim() || rejectMutation.isPending}
                className="px-3 py-1.5 text-xs text-white bg-rose-600 hover:bg-rose-700 rounded-lg font-semibold disabled:opacity-50"
              >
                Confirm Rejection
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
