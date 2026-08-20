import React, { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { StatusBadge } from '../../admin/components/StatusBadge';
import { Modal } from '../../admin/components/Modal';
import { ChevronLeft, MapPin, RotateCcw, Truck, XCircle } from 'lucide-react';

export const OrderDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [isRefundModalOpen, setIsRefundModalOpen] = useState(false);
  const [refundReason, setRefundReason] = useState('');
  const [refundSuccess, setRefundSuccess] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.customerOrderDetail(id || ''),
    queryFn: () => storefrontApi.getCustomerOrderDetails(id!),
    enabled: !!id,
  });

  const order = data?.order;

  const cancelMutation = useMutation({
    mutationFn: () => storefrontApi.cancelCustomerOrder(id!, 'Cancelled by customer via portal'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: storefrontKeys.customerOrderDetail(id!) });
      queryClient.invalidateQueries({ queryKey: storefrontKeys.customerOrders() });
    },
  });

  const refundMutation = useMutation({
    mutationFn: () => storefrontApi.createRefundRequest({ order_id: id!, reason: refundReason }),
    onSuccess: () => {
      setRefundSuccess(true);
      setTimeout(() => {
        setIsRefundModalOpen(false);
        setRefundSuccess(false);
        setRefundReason('');
      }, 2000);
    },
  });

  if (isLoading) {
    return <div className="max-w-4xl mx-auto px-4 py-20 text-center text-slate-400">Loading order details...</div>;
  }

  if (!order) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-20 text-center">
        <h2 className="text-2xl font-bold text-slate-800">Order Not Found</h2>
        <Link to="/account/orders" className="text-sm text-indigo-600 font-semibold mt-2 inline-block">
          ← Back to Order History
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Back Button */}
      <Link
        to="/account/orders"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-500 hover:text-slate-900 transition"
      >
        <ChevronLeft className="w-4 h-4" />
        <span>Back to Orders</span>
      </Link>

      {/* Header */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-slate-200/80 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Order Details</span>
          <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight font-mono mt-1">
            {order.order_number}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Placed on {order.created_at ? new Date(order.created_at).toLocaleString() : '-'}
          </p>
        </div>
        <StatusBadge status={order.status} className="text-sm px-3.5 py-1" />
      </div>

      {/* Delivery Tracking Link if available */}
      {order.tracking_number && (
        <div className="bg-indigo-50 border border-indigo-100 rounded-2xl p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Truck className="w-5 h-5 text-indigo-600" />
            <div>
              <p className="text-xs font-bold text-indigo-950">Shipment in Transit</p>
              <p className="text-[11px] text-indigo-700 font-mono">Tracking #: {order.tracking_number}</p>
            </div>
          </div>
          <Link
            to={`/tracking/${order.tracking_number}`}
            className="px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold shadow-sm transition"
          >
            Track Parcel
          </Link>
        </div>
      )}

      {/* Items List */}
      <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-4">
        <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Ordered Items</h3>
        <div className="divide-y divide-slate-100">
          {order.items?.map((item) => (
            <div key={item.id} className="py-3.5 flex items-center justify-between text-xs">
              <div>
                <p className="font-bold text-slate-900 text-sm">{item.product_name}</p>
                <p className="text-slate-500 font-mono mt-0.5">
                  {item.variant_name} ({item.sku}) • Qty: {item.quantity}
                </p>
              </div>
              <span className="font-bold text-slate-900 text-sm">
                ${parseFloat(String(item.line_total)).toFixed(2)}
              </span>
            </div>
          ))}
        </div>

        {/* Totals */}
        <div className="pt-4 border-t border-slate-100 space-y-2 text-xs text-slate-600">
          <div className="flex justify-between">
            <span>Subtotal</span>
            <span className="font-semibold text-slate-900">
              ${parseFloat(String(order.subtotal_amount || 0)).toFixed(2)}
            </span>
          </div>
          <div className="flex justify-between">
            <span>Shipping ({order.delivery_option})</span>
            <span className="font-semibold text-slate-900">
              ${parseFloat(String(order.shipping_amount || 0)).toFixed(2)}
            </span>
          </div>
          <div className="flex justify-between text-base font-extrabold text-slate-900 pt-2 border-t border-slate-100">
            <span>Total Paid</span>
            <span className="text-indigo-600">${parseFloat(String(order.total_amount)).toFixed(2)}</span>
          </div>
        </div>
      </div>

      {/* Shipping Address */}
      <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-2 text-xs text-slate-600">
        <div className="flex items-center gap-2 font-bold text-slate-900 text-sm mb-2">
          <MapPin className="w-4 h-4 text-indigo-600" />
          <span>Shipping Address</span>
        </div>
        <p className="font-bold text-slate-800">{order.shipping_address?.full_name}</p>
        <p>{order.shipping_address?.street_address_1}</p>
        {order.shipping_address?.street_address_2 && <p>{order.shipping_address?.street_address_2}</p>}
        <p>
          {order.shipping_address?.city}, {order.shipping_address?.state_or_province}{' '}
          {order.shipping_address?.postal_code}, {order.shipping_address?.country}
        </p>
        <p className="text-slate-500 pt-1">Phone: {order.shipping_address?.phone_number}</p>
      </div>

      {/* Customer Action Buttons */}
      <div className="flex flex-wrap items-center justify-between gap-4 pt-4">
        {order.is_cancellable && (
          <button
            onClick={() => cancelMutation.mutate()}
            disabled={cancelMutation.isPending}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-rose-50 hover:bg-rose-100 text-rose-700 font-bold text-xs rounded-xl transition"
          >
            <XCircle className="w-4 h-4" />
            <span>Cancel Order</span>
          </button>
        )}

        {['PAYMENT_CONFIRMED', 'PROCESSING', 'SHIPPED', 'DELIVERED'].includes(order.status) && (
          <button
            onClick={() => setIsRefundModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold text-xs rounded-xl transition"
          >
            <RotateCcw className="w-4 h-4" />
            <span>Request Return / Refund</span>
          </button>
        )}
      </div>

      {/* Return / Refund Submission Modal */}
      {isRefundModalOpen && (
        <Modal
          isOpen={isRefundModalOpen}
          onClose={() => setIsRefundModalOpen(false)}
          title={`Return Request for ${order.order_number}`}
          size="md"
        >
          {refundSuccess ? (
            <div className="py-8 text-center text-emerald-600 font-bold text-sm">
              Your refund claim has been submitted and is under review by our customer care team.
            </div>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (refundReason.trim()) refundMutation.mutate();
              }}
              className="space-y-4"
            >
              <p className="text-xs text-slate-600">
                Please describe the reason for return (e.g. damaged upon arrival, incorrect item, size misfit).
              </p>
              <textarea
                required
                rows={4}
                value={refundReason}
                onChange={(e) => setRefundReason(e.target.value)}
                placeholder="Explain reason for return claim..."
                className="w-full px-3.5 py-2.5 border border-slate-300 rounded-xl text-sm outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <div className="flex justify-end gap-3 pt-3 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setIsRefundModalOpen(false)}
                  className="px-4 py-2 text-sm text-slate-700 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={refundMutation.isPending || !refundReason.trim()}
                  className="px-4 py-2 text-sm text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg font-medium transition disabled:opacity-50"
                >
                  {refundMutation.isPending ? 'Submitting...' : 'Submit Claim'}
                </button>
              </div>
            </form>
          )}
        </Modal>
      )}
    </div>
  );
};
