import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { CheckCircle2, CreditCard, DollarSign, Lock, ShieldCheck } from 'lucide-react';

export const PaymentPage: React.FC = () => {
  const { orderId } = useParams<{ orderId: string }>();
  const navigate = useNavigate();
  const [selectedProvider, setSelectedProvider] = useState('STRIPE');
  const [errorMessage, setErrorMessage] = useState('');

  const { data: config } = useQuery({
    queryKey: storefrontKeys.config(),
    queryFn: storefrontApi.getPublicConfig,
  });

  const { data: orderData } = useQuery({
    queryKey: storefrontKeys.customerOrderDetail(orderId || ''),
    queryFn: () => storefrontApi.getCustomerOrderDetails(orderId!),
    enabled: !!orderId,
  });

  const order = orderData?.order;
  const features = config?.features;

  const paymentMutation = useMutation({
    mutationFn: async () => {
      // 1. Initialize Payment
      const initRes = await storefrontApi.initializePayment({
        order_id: orderId!,
        provider: selectedProvider,
      });

      // 2. Authoritative Verification
      const verifyRes = await storefrontApi.verifyPayment({
        reference: initRes.reference,
        provider: selectedProvider,
      });
      return verifyRes;
    },
    onSuccess: (res) => {
      navigate(`/order-confirmation/${orderId}`);
    },
    onError: (err: any) => {
      setErrorMessage(err?.message || 'Payment processing error. Please retry.');
    },
  });

  const handlePay = (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage('');
    paymentMutation.mutate();
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-12 space-y-8">
      <div className="text-center space-y-2">
        <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-indigo-600 flex items-center justify-center mx-auto mb-2">
          <Lock className="w-6 h-6" />
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Secure Payment</h1>
        <p className="text-xs text-slate-500">
          Order Reference: <strong className="font-mono text-slate-800">{order?.order_number || orderId}</strong>
        </p>
      </div>

      {errorMessage && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold text-center">
          {errorMessage}
        </div>
      )}

      <form onSubmit={handlePay} className="bg-white p-6 sm:p-8 rounded-3xl border border-slate-200/80 shadow-lg space-y-6">
        <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
          Choose Payment Method
        </h3>

        <div className="space-y-3">
          {/* Stripe Option */}
          {features?.stripe_enabled !== false && (
            <label
              className={`p-4 rounded-2xl border-2 cursor-pointer transition flex items-center justify-between ${
                selectedProvider === 'STRIPE'
                  ? 'border-indigo-600 bg-indigo-50/50'
                  : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="payment_provider"
                  value="STRIPE"
                  checked={selectedProvider === 'STRIPE'}
                  onChange={() => setSelectedProvider('STRIPE')}
                  className="w-4 h-4 text-indigo-600"
                />
                <div>
                  <p className="text-sm font-bold text-slate-900">Credit / Debit Card (Stripe)</p>
                  <p className="text-xs text-slate-500">Visa, Mastercard, American Express</p>
                </div>
              </div>
              <CreditCard className="w-5 h-5 text-slate-400" />
            </label>
          )}

          {/* Paystack Option */}
          {features?.paystack_enabled && (
            <label
              className={`p-4 rounded-2xl border-2 cursor-pointer transition flex items-center justify-between ${
                selectedProvider === 'PAYSTACK'
                  ? 'border-indigo-600 bg-indigo-50/50'
                  : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="payment_provider"
                  value="PAYSTACK"
                  checked={selectedProvider === 'PAYSTACK'}
                  onChange={() => setSelectedProvider('PAYSTACK')}
                  className="w-4 h-4 text-indigo-600"
                />
                <div>
                  <p className="text-sm font-bold text-slate-900">Paystack Checkout</p>
                  <p className="text-xs text-slate-500">Cards, Bank Transfers & Mobile Money</p>
                </div>
              </div>
              <span className="text-xs font-bold text-indigo-600">Paystack</span>
            </label>
          )}

          {/* Cash on Delivery Option */}
          {features?.cash_on_delivery_enabled !== false && (
            <label
              className={`p-4 rounded-2xl border-2 cursor-pointer transition flex items-center justify-between ${
                selectedProvider === 'CASH_ON_DELIVERY'
                  ? 'border-indigo-600 bg-indigo-50/50'
                  : 'border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="payment_provider"
                  value="CASH_ON_DELIVERY"
                  checked={selectedProvider === 'CASH_ON_DELIVERY'}
                  onChange={() => setSelectedProvider('CASH_ON_DELIVERY')}
                  className="w-4 h-4 text-indigo-600"
                />
                <div>
                  <p className="text-sm font-bold text-slate-900">Cash on Delivery (COD)</p>
                  <p className="text-xs text-slate-500">Pay courier in cash upon package delivery</p>
                </div>
              </div>
              <DollarSign className="w-5 h-5 text-slate-400" />
            </label>
          )}
        </div>

        {/* Amount to Pay */}
        <div className="p-4 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
          <span className="text-xs font-bold text-slate-500 uppercase">Amount Due</span>
          <span className="text-xl font-extrabold text-slate-900">
            ${parseFloat(String(order?.total_amount || 0)).toFixed(2)}
          </span>
        </div>

        {/* Security Notice */}
        <div className="flex items-center gap-2 text-xs text-slate-500 justify-center">
          <ShieldCheck className="w-4 h-4 text-emerald-500" />
          <span>Server-to-Server encrypted payment verification</span>
        </div>

        <button
          type="submit"
          disabled={paymentMutation.isPending}
          className="w-full py-4 px-4 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-600/30 transition disabled:opacity-50"
        >
          {paymentMutation.isPending ? 'Verifying Payment...' : 'Authorize & Complete Order'}
        </button>
      </form>
    </div>
  );
};
