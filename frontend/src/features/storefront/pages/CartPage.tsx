import React from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { useCartStore } from '../store/cartStore';
import { PriceDisplay } from '../components/PriceDisplay';
import { RecommendationCarousel } from '../components/RecommendationCarousel';
import { ArrowRight, Minus, Plus, ShoppingBag, Trash2 } from 'lucide-react';

export const CartPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { cartSessionId } = useCartStore();

  const { data, isLoading } = useQuery({
    queryKey: storefrontKeys.cart(cartSessionId),
    queryFn: () => storefrontApi.getCart(cartSessionId),
  });

  const cart = data?.cart;
  const items = cart?.items || [];

  const updateQtyMutation = useMutation({
    mutationFn: ({ itemId, qty }: { itemId: string; qty: number }) =>
      storefrontApi.updateCartItem(itemId, qty, cartSessionId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: storefrontKeys.cart(cartSessionId) }),
  });

  const removeItemMutation = useMutation({
    mutationFn: (itemId: string) => storefrontApi.removeCartItem(itemId, cartSessionId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: storefrontKeys.cart(cartSessionId) }),
  });

  if (isLoading) {
    return <div className="max-w-7xl mx-auto px-4 py-20 text-center text-slate-400">Loading shopping cart...</div>;
  }

  if (items.length === 0) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-24 text-center space-y-4">
        <ShoppingBag className="w-16 h-16 mx-auto text-slate-300 stroke-1" />
        <h2 className="text-2xl font-bold text-slate-900">Your Cart is Empty</h2>
        <p className="text-xs text-slate-500 max-w-sm mx-auto">
          Explore our wide range of premium merchandise and add items to your cart.
        </p>
        <Link
          to="/shop"
          className="inline-flex items-center px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs rounded-xl shadow-md shadow-indigo-600/20 transition"
        >
          Explore Catalog
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-12">
      <div>
        <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Shopping Cart</h1>
        <p className="text-xs text-slate-500 mt-1">{items.length} items in your order</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-10 items-start">
        {/* Cart Line Items */}
        <div className="lg:col-span-2 space-y-4">
          {items.map((item) => (
            <div
              key={item.id}
              className="bg-white p-4 sm:p-5 rounded-2xl border border-slate-200/80 shadow-sm flex flex-col sm:flex-row items-center gap-4"
            >
              <div className="w-20 h-20 rounded-xl bg-slate-100 flex-shrink-0 overflow-hidden flex items-center justify-center">
                <img
                  src={
                    item.image_url ||
                    'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=200&auto=format&fit=crop&q=80'
                  }
                  alt={item.product_name}
                  className="w-full h-full object-cover"
                />
              </div>

              <div className="flex-1 min-w-0 text-center sm:text-left">
                <h3 className="font-bold text-sm text-slate-900 line-clamp-1">{item.product_name}</h3>
                <p className="text-xs text-slate-500 font-mono mt-0.5">{item.variant_name}</p>
                <PriceDisplay price={item.unit_price} className="text-xs font-semibold mt-1" />
              </div>

              <div className="flex items-center gap-4">
                {/* Stepper */}
                <div className="flex items-center gap-2 bg-slate-100 rounded-xl p-1 border border-slate-200">
                  <button
                    onClick={() => {
                      if (item.quantity > 1) {
                        updateQtyMutation.mutate({ itemId: item.id, qty: item.quantity - 1 });
                      } else {
                        removeItemMutation.mutate(item.id);
                      }
                    }}
                    className="p-1.5 rounded-lg bg-white text-slate-700 hover:text-slate-900 shadow-sm"
                  >
                    <Minus className="w-3.5 h-3.5" />
                  </button>
                  <span className="w-6 text-center text-xs font-bold text-slate-900">{item.quantity}</span>
                  <button
                    onClick={() =>
                      updateQtyMutation.mutate({ itemId: item.id, qty: item.quantity + 1 })
                    }
                    className="p-1.5 rounded-lg bg-white text-slate-700 hover:text-slate-900 shadow-sm"
                  >
                    <Plus className="w-3.5 h-3.5" />
                  </button>
                </div>

                <PriceDisplay price={item.line_total} className="text-sm font-bold text-indigo-600 min-w-[70px] text-right" />

                <button
                  onClick={() => removeItemMutation.mutate(item.id)}
                  className="p-2 text-slate-400 hover:text-rose-600 rounded-lg hover:bg-rose-50 transition"
                  title="Remove item"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Order Summary Checkout Card */}
        <div className="bg-white p-6 rounded-3xl border border-slate-200/80 shadow-sm space-y-6">
          <h3 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
            Order Summary
          </h3>

          <div className="space-y-3 text-xs text-slate-600">
            <div className="flex justify-between">
              <span>Subtotal</span>
              <span className="font-semibold text-slate-900">
                ${parseFloat(String(cart?.subtotal_amount || 0)).toFixed(2)}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Estimated Shipping</span>
              <span className="font-semibold text-emerald-600">
                {parseFloat(String(cart?.shipping_amount || 0)) === 0 ? 'FREE' : `$${cart?.shipping_amount}`}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Estimated Tax</span>
              <span className="font-semibold text-slate-900">
                ${parseFloat(String(cart?.tax_amount || 0)).toFixed(2)}
              </span>
            </div>
            <div className="flex justify-between text-base font-extrabold text-slate-900 pt-3 border-t border-slate-100">
              <span>Total Amount</span>
              <span className="text-indigo-600">${parseFloat(String(cart?.total_amount || 0)).toFixed(2)}</span>
            </div>
          </div>

          <Link
            to="/checkout"
            className="w-full py-3.5 px-4 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-indigo-600/25 transition-all"
          >
            <span>Proceed to Checkout</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Cart Page Recommendations (Frequently Bought Together, Popular) */}
      <section className="pt-12 border-t border-slate-100">
        <RecommendationCarousel context="CART_PAGE" limit={4} />
      </section>
    </div>
  );
};
