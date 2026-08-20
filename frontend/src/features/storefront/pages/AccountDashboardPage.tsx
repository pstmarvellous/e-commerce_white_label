import React from 'react';
import { Link } from 'react-router-dom';
import { useAuthStore } from '../../auth/store/authStore';
import { Headphones, MapPin, Package, RotateCcw, User } from 'lucide-react';

export const AccountDashboardPage: React.FC = () => {
  const { user } = useAuthStore();

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      {/* Welcome Header */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-slate-200/80 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-4 text-center sm:text-left">
          <div className="w-16 h-16 rounded-2xl bg-indigo-50 text-indigo-600 font-bold text-xl flex items-center justify-center border border-indigo-100">
            {user?.first_name?.[0] || user?.email?.[0]?.toUpperCase() || 'U'}
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">
              Hello, {user?.first_name ? `${user.first_name} ${user.last_name}` : user?.email}!
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">{user?.email}</p>
          </div>
        </div>
      </div>

      {/* Shortcuts Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <Link
          to="/account/orders"
          className="p-6 bg-white rounded-3xl border border-slate-200/80 hover:border-indigo-200 shadow-sm hover:shadow-md transition space-y-3"
        >
          <div className="p-3 bg-indigo-50 text-indigo-600 rounded-2xl w-fit">
            <Package className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Order History</h3>
          <p className="text-xs text-slate-500">Track shipments, download invoices, cancel orders</p>
        </Link>

        <Link
          to="/account/refunds"
          className="p-6 bg-white rounded-3xl border border-slate-200/80 hover:border-indigo-200 shadow-sm hover:shadow-md transition space-y-3"
        >
          <div className="p-3 bg-amber-50 text-amber-600 rounded-2xl w-fit">
            <RotateCcw className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Returns & Refunds</h3>
          <p className="text-xs text-slate-500">Submit return claims and view refund statuses</p>
        </Link>

        <Link
          to="/account/addresses"
          className="p-6 bg-white rounded-3xl border border-slate-200/80 hover:border-indigo-200 shadow-sm hover:shadow-md transition space-y-3"
        >
          <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl w-fit">
            <MapPin className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Saved Addresses</h3>
          <p className="text-xs text-slate-500">Manage default shipping & billing destinations</p>
        </Link>

        <Link
          to="/support"
          className="p-6 bg-white rounded-3xl border border-slate-200/80 hover:border-indigo-200 shadow-sm hover:shadow-md transition space-y-3"
        >
          <div className="p-3 bg-purple-50 text-purple-600 rounded-2xl w-fit">
            <Headphones className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-900">Customer Care</h3>
          <p className="text-xs text-slate-500">Contact AI support or submit assistance inquiries</p>
        </Link>
      </div>
    </div>
  );
};
