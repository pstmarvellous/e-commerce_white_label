import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { storefrontApi } from '../api/storefront-api';
import { storefrontKeys } from '../api/query-keys';
import { useCartStore } from '../store/cartStore';
import { useAuthStore } from '../../auth/store/authStore';
import { CartDrawer } from './CartDrawer';
import { ChatbotWidget } from './ChatbotWidget';
import {
  FolderTree,
  Headphones,
  Heart,
  HelpCircle,
  Menu,
  RotateCcw,
  Search,
  ShieldCheck,
  ShoppingBag,
  Store,
  Truck,
  User,
  X,
} from 'lucide-react';

export const StorefrontLayout: React.FC = () => {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { openCartDrawer, cartSessionId } = useCartStore();
  const { user, isAuthenticated, clearAuth } = useAuthStore();

  const { data: config } = useQuery({
    queryKey: storefrontKeys.config(),
    queryFn: storefrontApi.getPublicConfig,
  });

  const { data: cartData } = useQuery({
    queryKey: storefrontKeys.cart(cartSessionId),
    queryFn: () => storefrontApi.getCart(cartSessionId),
  });

  const storeName = config?.store?.name || 'CommerceForge';
  const cartItemCount = cartData?.cart?.items?.length || 0;
  const freeShippingThreshold = config?.features?.free_shipping_threshold || 100;

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/search?q=${encodeURIComponent(searchQuery.trim())}`);
      setMobileMenuOpen(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col font-sans">
      {/* Top Banner */}
      <div className="bg-slate-900 text-slate-300 text-xs py-2 px-4 text-center font-medium">
        <span>✨ Free express shipping on all orders over ${freeShippingThreshold}!</span>
      </div>

      {/* Main Sticky Navigation Bar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md border-b border-slate-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          {/* Mobile Menu Button */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 md:hidden"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>

          {/* Brand Logo */}
          <Link to="/" className="flex items-center gap-2.5 flex-shrink-0">
            {config?.branding?.logo ? (
              <img src={config.branding.logo} alt={storeName} className="h-8 w-auto object-contain" />
            ) : (
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-indigo-500 flex items-center justify-center text-white font-bold text-base shadow-md shadow-indigo-600/20">
                CF
              </div>
            )}
            <span className="font-bold text-lg text-slate-900 tracking-tight">{storeName}</span>
          </Link>

          {/* Desktop Nav Links */}
          <nav className="hidden md:flex items-center gap-6 text-sm font-semibold text-slate-600">
            <NavLink
              to="/"
              className={({ isActive }) =>
                `hover:text-indigo-600 transition ${isActive ? 'text-indigo-600 font-bold' : ''}`
              }
            >
              Home
            </NavLink>
            <NavLink
              to="/shop"
              className={({ isActive }) =>
                `hover:text-indigo-600 transition ${isActive ? 'text-indigo-600 font-bold' : ''}`
              }
            >
              Shop All
            </NavLink>
            <NavLink
              to="/categories"
              className={({ isActive }) =>
                `hover:text-indigo-600 transition ${isActive ? 'text-indigo-600 font-bold' : ''}`
              }
            >
              Categories
            </NavLink>
            <NavLink
              to="/support"
              className={({ isActive }) =>
                `hover:text-indigo-600 transition ${isActive ? 'text-indigo-600 font-bold' : ''}`
              }
            >
              Help & Policies
            </NavLink>
          </nav>

          {/* Search Bar */}
          <form onSubmit={handleSearchSubmit} className="hidden lg:flex flex-1 max-w-xs relative">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search products..."
              className="w-full pl-9 pr-4 py-2 bg-slate-100 border border-transparent rounded-full text-xs outline-none focus:bg-white focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100 transition"
            />
          </form>

          {/* Action Icons */}
          <div className="flex items-center gap-3">
            {/* Account Link */}
            {isAuthenticated ? (
              <Link
                to="/account"
                className="p-2 rounded-xl text-slate-700 hover:bg-slate-100 transition flex items-center gap-2"
                title="Account Dashboard"
              >
                <div className="w-7 h-7 rounded-full bg-indigo-50 text-indigo-700 font-bold text-xs flex items-center justify-center border border-indigo-200">
                  {user?.first_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
                </div>
                <span className="hidden sm:inline text-xs font-semibold">{user?.first_name || 'Account'}</span>
              </Link>
            ) : (
              <Link
                to="/login"
                className="p-2 rounded-xl text-slate-700 hover:bg-slate-100 transition flex items-center gap-1.5 text-xs font-semibold"
              >
                <User className="w-4 h-4 text-slate-600" />
                <span className="hidden sm:inline">Sign In</span>
              </Link>
            )}

            {/* Cart Drawer Trigger */}
            <button
              onClick={openCartDrawer}
              className="relative p-2.5 rounded-xl bg-slate-100 hover:bg-indigo-50 text-slate-700 hover:text-indigo-600 transition"
              title="View Cart"
            >
              <ShoppingBag className="w-5 h-5" />
              {cartItemCount > 0 && (
                <span className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-indigo-600 text-white text-[10px] font-bold flex items-center justify-center shadow-md animate-scale">
                  {cartItemCount}
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Mobile Dropdown Menu */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-slate-100 bg-white p-4 space-y-4 shadow-lg animate-in slide-in-from-top-2">
            <form onSubmit={handleSearchSubmit} className="relative">
              <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search catalog products..."
                className="w-full pl-9 pr-4 py-2.5 bg-slate-100 border border-transparent rounded-xl text-xs outline-none"
              />
            </form>

            <nav className="flex flex-col space-y-2 text-sm font-semibold text-slate-700">
              <Link to="/" onClick={() => setMobileMenuOpen(false)} className="px-3 py-2 rounded-lg hover:bg-slate-50">
                Home
              </Link>
              <Link to="/shop" onClick={() => setMobileMenuOpen(false)} className="px-3 py-2 rounded-lg hover:bg-slate-50">
                Shop All Products
              </Link>
              <Link to="/categories" onClick={() => setMobileMenuOpen(false)} className="px-3 py-2 rounded-lg hover:bg-slate-50">
                Categories
              </Link>
              <Link to="/account/orders" onClick={() => setMobileMenuOpen(false)} className="px-3 py-2 rounded-lg hover:bg-slate-50">
                My Orders
              </Link>
              <Link to="/support" onClick={() => setMobileMenuOpen(false)} className="px-3 py-2 rounded-lg hover:bg-slate-50">
                Customer Support & Tracking
              </Link>
            </nav>
          </div>
        )}
      </header>

      {/* Main Page Body */}
      <main className="flex-1">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-slate-950 text-slate-400 border-t border-slate-900 mt-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14 grid grid-cols-1 md:grid-cols-4 gap-8">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <div className="w-7 h-7 rounded-lg bg-indigo-600 text-white font-bold text-xs flex items-center justify-center">
                CF
              </div>
              <span className="font-bold text-white text-base">{storeName}</span>
            </div>
            <p className="text-xs text-slate-500 leading-relaxed mb-4">
              {config?.store?.description ||
                'High-performance white-label multi-category e-commerce storefront powered by CommerceForge.'}
            </p>
            <p className="text-xs text-slate-400">
              Support: <span className="text-slate-200">{config?.store?.support_email || 'support@commerceforge.local'}</span>
            </p>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-200 mb-4">Shop & Discover</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link to="/shop" className="hover:text-white transition">
                  All Products
                </Link>
              </li>
              <li>
                <Link to="/categories" className="hover:text-white transition">
                  Category Directory
                </Link>
              </li>
              <li>
                <Link to="/shop?sort=popular" className="hover:text-white transition">
                  Trending Best Sellers
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-200 mb-4">Customer Care</h4>
            <ul className="space-y-2 text-xs">
              <li>
                <Link to="/account/orders" className="hover:text-white transition">
                  Track Orders
                </Link>
              </li>
              <li>
                <Link to="/account/refunds" className="hover:text-white transition">
                  Return & Refund Claims
                </Link>
              </li>
              <li>
                <Link to="/support" className="hover:text-white transition">
                  Shipping Policy & FAQ
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-200 mb-4">Trust & Security</h4>
            <div className="space-y-3 text-xs">
              <div className="flex items-center gap-2 text-slate-300">
                <ShieldCheck className="w-4 h-4 text-emerald-400" />
                <span>256-Bit Encrypted Payment Gateways</span>
              </div>
              <div className="flex items-center gap-2 text-slate-300">
                <Truck className="w-4 h-4 text-indigo-400" />
                <span>Live Carrier Consignment Tracking</span>
              </div>
              <div className="flex items-center gap-2 text-slate-300">
                <RotateCcw className="w-4 h-4 text-amber-400" />
                <span>30-Day Money Back Return Policy</span>
              </div>
            </div>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 border-t border-slate-900 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-600 gap-4">
          <p>© {new Date().getFullYear()} {storeName}. All rights reserved.</p>
          <div className="flex items-center gap-4">
            <Link to="/admin" className="hover:text-slate-400">
              Admin Portal
            </Link>
          </div>
        </div>
      </footer>

      {/* Global Slide-over Cart & Floating AI Chatbot */}
      <CartDrawer />
      {config?.features?.chatbot_enabled !== false && <ChatbotWidget />}
    </div>
  );
};
