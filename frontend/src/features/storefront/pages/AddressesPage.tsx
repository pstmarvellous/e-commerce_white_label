import React from 'react';
import { useAuthStore } from '../../auth/store/authStore';
import { MapPin, Plus } from 'lucide-react';

export const AddressesPage: React.FC = () => {
  const { user } = useAuthStore();

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">Saved Addresses</h1>
          <p className="text-xs text-slate-500 mt-1">Manage delivery addresses for seamless 1-click checkout</p>
        </div>
        <button
          type="button"
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold transition shadow-sm"
        >
          <Plus className="w-4 h-4" />
          <span>Add New Address</span>
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-3xl border-2 border-indigo-600 shadow-sm space-y-2 relative">
          <div className="flex items-center justify-between">
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-indigo-50 text-indigo-700 uppercase">
              Default Shipping
            </span>
            <MapPin className="w-4 h-4 text-indigo-600" />
          </div>
          <h3 className="font-bold text-slate-900 text-sm">{user?.first_name ? `${user.first_name} ${user.last_name}` : 'Primary Account'}</h3>
          <p className="text-xs text-slate-600">123 Market Street, Suite 400</p>
          <p className="text-xs text-slate-600">Boston, MA 02108, United States</p>
          <p className="text-xs text-slate-400 pt-2">Phone: {user?.phone_number || '+1 555-0199'}</p>
        </div>
      </div>
    </div>
  );
};
