import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { useMutation, useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { useCartStore } from '../store/cartStore';
import { useAuthStore } from '../../auth/store/authStore';
import { zodResolver } from '../../admin/components/ZodResolver';
import { CheckCircle2, Lock, ShieldCheck, Truck } from 'lucide-react';

const checkoutSchema = z.object({
  customer_email: z.string().email('Please enter a valid email address'),
  full_name: z.string().min(2, 'Full name is required'),
  phone_number: z.string().min(5, 'Valid phone number is required'),
  street_address_1: z.string().min(5, 'Street address is required'),
  street_address_2: z.string().optional(),
  city: z.string().min(2, 'City is required'),
  state_or_province: z.string().min(2, 'State or province is required'),
  postal_code: z.string().min(3, 'Postal code is required'),
  country: z.string().min(2, 'Country code is required'),
  delivery_option: z.enum(['STANDARD', 'EXPRESS']),
});

type CheckoutFormData = z.infer<typeof checkoutSchema>;

export const CheckoutPage: React.FC = () => {
  const navigate = useNavigate();
  const { cartSessionId } = useCartStore();
  const { user } = useAuthStore();
  const [errorMessage, setErrorMessage] = useState('');

  const { data: cartData } = useQuery({
    queryKey: storefrontKeys.cart(cartSessionId),
    queryFn: () => storefrontApi.getCart(cartSessionId),
  });

  const cart = cartData?.cart;
  const items = cart?.items || [];

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<CheckoutFormData>({
    resolver: zodResolver(checkoutSchema),
    defaultValues: {
      customer_email: user?.email || '',
      full_name: user?.first_name ? `${user.first_name} ${user.last_name}` : '',
      phone_number: user?.phone_number || '+1 555-0199',
      street_address_1: '123 Market Street',
      city: 'Boston',
      state_or_province: 'MA',
      postal_code: '02108',
      country: 'US',
      delivery_option: 'STANDARD',
    },
  });

  const selectedDelivery = watch('delivery_option');

  const checkoutMutation = useMutation({
    mutationFn: (data: CheckoutFormData) => {
      return storefrontApi.checkout(
        {
          customer_email: data.customer_email,
          delivery_option: data.delivery_option,
          shipping_address: {
            full_name: data.full_name,
            phone_number: data.phone_number,
            street_address_1: data.street_address_1,
            street_address_2: data.street_address_2 || '',
            city: data.city,
            state_or_province: data.state_or_province,
            postal_code: data.postal_code,
            country: data.country,
          },
        },
        cartSessionId
      );
    },
    onSuccess: (res) => {
      navigate(`/payment/${res.order_id}`, { state: { orderNumber: res.order_number } });
    },
    onError: (err: any) => {
      setErrorMessage(err?.message || 'Checkout failed. Please check your details or cart stock.');
    },
  });

  const onSubmit = (data: CheckoutFormData) => {
    setErrorMessage('');
    checkoutMutation.mutate(data);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Checkout</h1>
        <p className="text-xs text-slate-500 mt-1">Provide your delivery address and contact information</p>
      </div>

      {errorMessage && (
        <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold">
          {errorMessage}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="grid grid-cols-1 lg:grid-cols-3 gap-10">
        {/* Customer & Shipping Information */}
        <div className="lg:col-span-2 space-y-8">
          {/* Contact Details */}
          <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              1. Contact Information
            </h3>
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Email Address *
              </label>
              <input
                {...register('customer_email')}
                type="email"
                placeholder="you@example.com"
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none focus:bg-white focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
              {errors.customer_email && (
                <p className="text-xs text-rose-500 mt-1">{errors.customer_email.message}</p>
              )}
            </div>
          </div>

          {/* Shipping Address */}
          <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              2. Shipping Address
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Recipient Full Name *
                </label>
                <input
                  {...register('full_name')}
                  type="text"
                  placeholder="Jane Doe"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none focus:bg-white focus:border-indigo-500"
                />
                {errors.full_name && (
                  <p className="text-xs text-rose-500 mt-1">{errors.full_name.message}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Phone Number *
                </label>
                <input
                  {...register('phone_number')}
                  type="tel"
                  placeholder="+1 555-0199"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none focus:bg-white focus:border-indigo-500"
                />
                {errors.phone_number && (
                  <p className="text-xs text-rose-500 mt-1">{errors.phone_number.message}</p>
                )}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Street Address *
              </label>
              <input
                {...register('street_address_1')}
                type="text"
                placeholder="123 Commerce Way, Apt 4B"
                className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none focus:bg-white focus:border-indigo-500"
              />
              {errors.street_address_1 && (
                <p className="text-xs text-rose-500 mt-1">{errors.street_address_1.message}</p>
              )}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  City *
                </label>
                <input
                  {...register('city')}
                  type="text"
                  placeholder="Boston"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  State / Prov *
                </label>
                <input
                  {...register('state_or_province')}
                  type="text"
                  placeholder="MA"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Postal Code *
                </label>
                <input
                  {...register('postal_code')}
                  type="text"
                  placeholder="02108"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                  Country *
                </label>
                <input
                  {...register('country')}
                  type="text"
                  placeholder="US"
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-sm outline-none font-mono uppercase"
                />
              </div>
            </div>
          </div>

          {/* Delivery Option */}
          <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">
              3. Delivery Method
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <label
                className={`p-4 rounded-2xl border-2 cursor-pointer transition flex items-center justify-between ${
                  selectedDelivery === 'STANDARD'
                    ? 'border-indigo-600 bg-indigo-50/50'
                    : 'border-slate-200 hover:border-slate-300 bg-white'
                }`}
              >
                <div className="flex items-center gap-3">
                  <input
                    {...register('delivery_option')}
                    type="radio"
                    value="STANDARD"
                    className="w-4 h-4 text-indigo-600"
                  />
                  <div>
                    <p className="text-sm font-bold text-slate-900">Standard Delivery</p>
                    <p className="text-xs text-slate-500">3-5 business days</p>
                  </div>
                </div>
                <span className="text-xs font-bold text-slate-800">FREE</span>
              </label>

              <label
                className={`p-4 rounded-2xl border-2 cursor-pointer transition flex items-center justify-between ${
                  selectedDelivery === 'EXPRESS'
                    ? 'border-indigo-600 bg-indigo-50/50'
                    : 'border-slate-200 hover:border-slate-300 bg-white'
                }`}
              >
                <div className="flex items-center gap-3">
                  <input
                    {...register('delivery_option')}
                    type="radio"
                    value="EXPRESS"
                    className="w-4 h-4 text-indigo-600"
                  />
                  <div>
                    <p className="text-sm font-bold text-slate-900">Express Courier</p>
                    <p className="text-xs text-slate-500">1-2 business days</p>
                  </div>
                </div>
                <span className="text-xs font-bold text-slate-800">+$15.00</span>
              </label>
            </div>
          </div>
        </div>

        {/* Order Summary & Place Order */}
        <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-6 h-fit sticky top-24">
          <h3 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
            Review Order Items ({items.length})
          </h3>

          <div className="divide-y divide-slate-100 max-h-56 overflow-y-auto pr-1">
            {items.map((item) => (
              <div key={item.id} className="py-2.5 flex items-center justify-between text-xs">
                <div>
                  <p className="font-bold text-slate-900 line-clamp-1">{item.product_name}</p>
                  <p className="text-slate-500">
                    {item.variant_name} × {item.quantity}
                  </p>
                </div>
                <span className="font-bold text-slate-800">${parseFloat(String(item.line_total)).toFixed(2)}</span>
              </div>
            ))}
          </div>

          <div className="space-y-2 text-xs text-slate-600 border-t border-slate-100 pt-3">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span className="font-semibold text-slate-900">
                ${parseFloat(String(cart?.subtotal_amount || 0)).toFixed(2)}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Shipping</span>
              <span className="font-semibold text-emerald-600">
                {selectedDelivery === 'EXPRESS' ? '$15.00' : 'FREE'}
              </span>
            </div>
            <div className="flex justify-between text-base font-extrabold text-slate-900 pt-2 border-t border-slate-100">
              <span>Total</span>
              <span className="text-indigo-600">
                $
                {(
                  parseFloat(String(cart?.total_amount || 0)) +
                  (selectedDelivery === 'EXPRESS' ? 15.0 : 0)
                ).toFixed(2)}
              </span>
            </div>
          </div>

          <button
            type="submit"
            disabled={checkoutMutation.isPending || items.length === 0}
            className="w-full py-4 px-4 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/30 transition-all disabled:opacity-50"
          >
            <Lock className="w-4 h-4" />
            <span>{checkoutMutation.isPending ? 'Placing Order...' : 'Continue to Payment'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
