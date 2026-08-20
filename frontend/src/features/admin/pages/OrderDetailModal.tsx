import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '../api/admin-api';
import { adminKeys } from '../api/query-keys';
import { Modal } from '../components/Modal';
import { StatusBadge } from '../components/StatusBadge';
import { PermissionGuard } from '../auth/PermissionGuard';
import { CheckCircle2, Clock, MapPin, PackageCheck, Truck, XCircle } from 'lucide-react';

interface OrderDetailModalProps {
  orderId: string | null;
  onClose: () => void;
}

export const OrderDetailModal: React.FC<OrderDetailModalProps> = ({ orderId, onClose }) => {
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: adminKeys.orderDetail(orderId || ''),
    queryFn: () => adminApi.getOrderDetails(orderId!),
    enabled: !!orderId,
  });

  const order = data?.order;

  const transitionMutation = useMutation({
    mutationFn: (toStatus: string) =>
      adminApi.transitionOrderStatus(orderId!, { status: toStatus, notes: `Transitioned by staff` }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: adminKeys.orders() });
      queryClient.invalidateQueries({ queryKey: adminKeys.orderDetail(orderId!) });
    },
  });

  if (!orderId) return null;

  return (
    <Modal isOpen={!!orderId} onClose={onClose} title={`Order Details: ${order?.order_number || ''}`} size="xl">
      {isLoading || !order ? (
        <div className="p-8 text-center animate-pulse text-slate-400">Loading order details...</div>
      ) : (
        <div className="space-y-6">
          {/* Header Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase">Customer Email</span>
              <p className="text-sm font-semibold text-slate-800">{order.customer_email}</p>
              <p className="text-xs text-slate-500">{order.shipping_address?.full_name}</p>
            </div>
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase">Current Status</span>
              <div className="mt-1">
                <StatusBadge status={order.status} />
              </div>
            </div>
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase">Total Amount</span>
              <p className="text-base font-bold text-slate-900">${parseFloat(String(order.total_amount)).toFixed(2)}</p>
              <p className="text-xs text-slate-500 font-medium">via {order.payment_status || 'Card'}</p>
            </div>
          </div>

          {/* Shipping Address */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 space-y-1 text-sm text-slate-700">
            <div className="flex items-center gap-2 font-bold text-slate-900 mb-2">
              <MapPin className="w-4 h-4 text-indigo-600" />
              <span>Shipping Destination ({order.delivery_option})</span>
            </div>
            <p>{order.shipping_address?.street_address_1}</p>
            {order.shipping_address?.street_address_2 && <p>{order.shipping_address?.street_address_2}</p>}
            <p>
              {order.shipping_address?.city}, {order.shipping_address?.state_or_province}{' '}
              {order.shipping_address?.postal_code}, {order.shipping_address?.country}
            </p>
            <p className="text-xs text-slate-500 pt-1">Contact: {order.shipping_address?.phone_number}</p>
          </div>

          {/* Line Items Table */}
          <div>
            <h4 className="text-xs font-bold uppercase text-slate-400 mb-2">Order Line Items</h4>
            <div className="border border-slate-200 rounded-xl overflow-hidden divide-y divide-slate-100">
              {order.items?.map((item) => (
                <div key={item.id} className="p-3.5 flex items-center justify-between bg-white text-sm">
                  <div>
                    <p className="font-bold text-slate-900">{item.product_name}</p>
                    <p className="text-xs text-slate-400 font-mono">
                      {item.variant_name} ({item.product_sku})
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-slate-900">
                      ${parseFloat(String(item.unit_price)).toFixed(2)} × {item.quantity}
                    </p>
                    <p className="text-xs font-bold text-indigo-600">
                      ${parseFloat(String(item.total_price)).toFixed(2)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* State Transition Actions */}
          <PermissionGuard permission="orders.update">
            <div className="border-t border-slate-200 pt-4">
              <h4 className="text-xs font-bold uppercase text-slate-400 mb-3">Order Fulfillment Actions</h4>
              <div className="flex flex-wrap gap-2">
                {order.status === 'PAYMENT_CONFIRMED' && (
                  <button
                    onClick={() => transitionMutation.mutate('PROCESSING')}
                    disabled={transitionMutation.isPending}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
                  >
                    <Clock className="w-3.5 h-3.5" />
                    <span>Begin Processing</span>
                  </button>
                )}

                {order.status === 'PROCESSING' && (
                  <button
                    onClick={() => transitionMutation.mutate('SHIPPED')}
                    disabled={transitionMutation.isPending}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
                  >
                    <Truck className="w-3.5 h-3.5" />
                    <span>Mark as Shipped</span>
                  </button>
                )}

                {order.status === 'SHIPPED' && (
                  <button
                    onClick={() => transitionMutation.mutate('DELIVERED')}
                    disabled={transitionMutation.isPending}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold shadow-sm transition"
                  >
                    <PackageCheck className="w-3.5 h-3.5" />
                    <span>Mark as Delivered</span>
                  </button>
                )}

                {!['DELIVERED', 'CANCELLED'].includes(order.status) && (
                  <button
                    onClick={() => transitionMutation.mutate('CANCELLED')}
                    disabled={transitionMutation.isPending}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 rounded-lg text-xs font-semibold transition"
                  >
                    <XCircle className="w-3.5 h-3.5" />
                    <span>Cancel Order</span>
                  </button>
                )}
              </div>
            </div>
          </PermissionGuard>
        </div>
      )}
    </Modal>
  );
};
