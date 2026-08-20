import React from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { useCartStore } from '../store/cartStore';
import { PriceDisplay } from '../components/PriceDisplay';
import { ArrowRight, Minus, Plus, ShoppingBag, Trash2, X } from 'lucide-react';

export const CartDrawer: React.FC = () => {
  const queryClient = useQueryClient();
  const { isCartDrawerOpen, closeCartDrawer, cartSessionId } = useCartStore();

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

  if (!isCartDrawerOpen) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-hidden">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-900/50 backdrop-blur-sm transition-opacity"
        onClick={closeCartDrawer}
      />

      <div className="fixed inset-y-0 right-0 pl-10 max-w-full flex">
        <div className="w-screen max-w-md bg-white shadow-2xl flex flex-col">
          {/* Header */}
          <div className="p-5 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
            <div className="flex items-center gap-2">
              <ShoppingBag className="w-5 h-5 text-indigo-600" />
              <h3 className="text-base font-bold text-slate-900">Your Shopping Cart</h3>
              <span className="px-2 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700">
                {items.length} items
              </span>
            </div>
            <button
              onClick={closeCartDrawer}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Cart Items List */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {isLoading ? (
              <div className="space-y-3 animate-pulse">
                {[1, 2].map((i) => (
                  <div key={i} className="h-20 bg-slate-100 rounded-xl"></div>
                ))}
              </div>
            ) : items.length === 0 ? (
              <div className="py-16 text-center text-slate-400">
                <ShoppingBag className="w-12 h-12 mx-auto mb-3 text-slate-300 stroke-1" />
                <p className="text-sm font-semibold text-slate-700">Your cart is currently empty</p>
                <p className="text-xs text-slate-500 mt-1">Discover trending products in our catalog</p>
                <button
                  onClick={closeCartDrawer}
                  className="mt-6 inline-flex items-center px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-sm transition"
                >
                  Start Shopping
                </button>
              </div>
            ) : (
              items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center gap-3 p-3 rounded-xl border border-slate-100 hover:border-slate-200 transition"
                >
                  <div className="w-16 h-16 rounded-lg bg-slate-100 flex-shrink-0 overflow-hidden flex items-center justify-center">
                    <img
                      src={
                        item.image_url ||
                        'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=200&auto=format&fit=crop&q=80'
                      }
                      alt={item.product_name}
                      className="w-full h-full object-cover"
                    />
                  </div>

                  <div className="flex-1 min-w-0">
                    <h4 className="text-xs font-bold text-slate-900 truncate">{item.product_name}</h4>
                    <p className="text-[11px] text-slate-500">{item.variant_name}</p>
                    <PriceDisplay price={item.unit_price} className="text-xs font-semibold mt-1" />
                  </div>

                  {/* Quantity Stepper */}
                  <div className="flex items-center gap-1.5 bg-slate-100 rounded-lg p-1">
                    <button
                      onClick={() => {
                        if (item.quantity > 1) {
                          updateQtyMutation.mutate({ itemId: item.id, qty: item.quantity - 1 });
                        } else {
                          removeItemMutation.mutate(item.id);
                        }
                      }}
                      className="p-1 rounded bg-white text-slate-600 hover:text-slate-900 shadow-sm"
                    >
                      <Minus className="w-3 h-3" />
                    </button>
                    <span className="w-5 text-center text-xs font-bold">{item.quantity}</span>
                    <button
                      onClick={() =>
                        updateQtyMutation.mutate({ itemId: item.id, qty: item.quantity + 1 })
                      }
                      className="p-1 rounded bg-white text-slate-600 hover:text-slate-900 shadow-sm"
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                  </div>

                  <button
                    onClick={() => removeItemMutation.mutate(item.id)}
                    className="p-1 text-slate-400 hover:text-rose-600"
                    title="Remove item"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))
            )}
          </div>

          {/* Footer Summary & Checkout */}
          {items.length > 0 && (
            <div className="p-5 border-t border-slate-100 bg-slate-50/50 space-y-4">
              <div className="space-y-1.5 text-xs text-slate-600">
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
                <div className="flex justify-between text-sm font-bold text-slate-900 pt-2 border-t border-slate-200">
                  <span>Total</span>
                  <span>${parseFloat(String(cart?.total_amount || 0)).toFixed(2)}</span>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <Link
                  to="/cart"
                  onClick={closeCartDrawer}
                  className="py-2.5 px-3 bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 rounded-xl text-center text-xs font-bold transition"
                >
                  View Cart
                </Link>
                <Link
                  to="/checkout"
                  onClick={closeCartDrawer}
                  className="py-2.5 px-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-center text-xs font-bold flex items-center justify-center gap-1.5 shadow-md shadow-indigo-600/20 transition"
                >
                  <span>Checkout</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
