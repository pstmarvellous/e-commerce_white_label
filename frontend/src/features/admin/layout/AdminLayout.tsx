import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Bell,
  Box,
  CreditCard,
  FolderTree,
  Headphones,
  Home,
  Layers,
  LogOut,
  Menu,
  RotateCcw,
  Settings,
  Shield,
  Sliders,
  Store,
  Tag,
  Truck,
  Users,
  X,
} from 'lucide-react';
import { useAuthStore } from '../../auth/store/authStore';
import { useAdminPermissions } from '../auth/useAdminPermissions';

interface NavItem {
  label: string;
  path: string;
  icon: React.ReactNode;
  permission?: string;
  badge?: number;
}

interface NavSection {
  title: string;
  items: NavItem[];
}

export const AdminLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, clearAuth } = useAuthStore();
  const { isSuperAdmin, isStoreAdmin } = useAdminPermissions();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    clearAuth();
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    navigate('/admin/login');
  };

  const navSections: NavSection[] = [
    {
      title: 'Overview',
      items: [
        { label: 'Dashboard', path: '/admin', icon: <Home className="w-4 h-4" /> },
        { label: 'Analytics', path: '/admin/analytics', icon: <BarChart3 className="w-4 h-4" /> },
      ],
    },
    {
      title: 'Catalog',
      items: [
        { label: 'Products', path: '/admin/products', icon: <Box className="w-4 h-4" /> },
        { label: 'Categories', path: '/admin/categories', icon: <FolderTree className="w-4 h-4" /> },
        { label: 'Attributes', path: '/admin/attributes', icon: <Sliders className="w-4 h-4" /> },
        { label: 'Inventory', path: '/admin/inventory', icon: <Layers className="w-4 h-4" /> },
      ],
    },
    {
      title: 'Sales & Fulfillment',
      items: [
        { label: 'Orders', path: '/admin/orders', icon: <Tag className="w-4 h-4" /> },
        { label: 'Payments', path: '/admin/payments', icon: <CreditCard className="w-4 h-4" /> },
        { label: 'Refunds', path: '/admin/refunds', icon: <RotateCcw className="w-4 h-4" /> },
        { label: 'Deliveries', path: '/admin/deliveries', icon: <Truck className="w-4 h-4" /> },
      ],
    },
    {
      title: 'Customers & Support',
      items: [
        { label: 'Customers', path: '/admin/customers', icon: <Users className="w-4 h-4" /> },
        { label: 'Support Tickets', path: '/admin/support', icon: <Headphones className="w-4 h-4" /> },
      ],
    },
    {
      title: 'Store Operations',
      items: [
        { label: 'Staff Management', path: '/admin/staff', icon: <Shield className="w-4 h-4" /> },
        { label: 'Roles & Permissions', path: '/admin/roles', icon: <Shield className="w-4 h-4" /> },
        { label: 'Notifications', path: '/admin/notifications', icon: <Bell className="w-4 h-4" /> },
        { label: 'Store Settings', path: '/admin/settings', icon: <Settings className="w-4 h-4" /> },
      ],
    },
  ];

  const getPageTitle = () => {
    for (const sec of navSections) {
      for (const item of sec.items) {
        if (item.path === location.pathname) return item.label;
      }
    }
    return 'Admin Dashboard';
  };

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Mobile Backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-900/50 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar Navigation */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-slate-900 text-slate-300 flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand Header */}
        <div className="h-16 flex items-center justify-between px-6 border-b border-slate-800 bg-slate-950/40">
          <Link to="/admin" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-indigo-600 to-indigo-400 flex items-center justify-center text-white font-bold shadow-md">
              CF
            </div>
            <div>
              <span className="font-bold text-white tracking-tight text-base">CommerceForge</span>
              <span className="block text-[10px] text-indigo-400 font-medium tracking-wider uppercase">
                Admin Console
              </span>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="p-1 rounded-lg text-slate-400 hover:text-white lg:hidden"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Nav Links */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
          {navSections.map((sec, idx) => (
            <div key={idx}>
              <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                {sec.title}
              </p>
              <div className="space-y-1">
                {sec.items.map((item) => (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/admin'}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center justify-between px-3 py-2 rounded-xl text-sm font-medium transition-all ${
                        isActive
                          ? 'bg-indigo-600 text-white shadow-sm font-semibold'
                          : 'text-slate-400 hover:bg-slate-800/80 hover:text-slate-200'
                      }`
                    }
                  >
                    <div className="flex items-center gap-3">
                      {item.icon}
                      <span>{item.label}</span>
                    </div>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Staff Profile & Logout */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/50">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3 overflow-hidden">
              <div className="w-9 h-9 rounded-full bg-slate-800 text-indigo-400 flex items-center justify-center font-bold text-sm border border-slate-700">
                {user?.first_name?.[0] || user?.email?.[0]?.toUpperCase() || 'A'}
              </div>
              <div className="overflow-hidden">
                <p className="text-sm font-medium text-white truncate">
                  {user?.first_name ? `${user.first_name} ${user.last_name}` : user?.email}
                </p>
                <p className="text-xs text-slate-500 truncate">
                  {isSuperAdmin ? 'Super Admin' : isStoreAdmin ? 'Store Admin' : 'Staff Member'}
                </p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Log out"
              className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Workspace Area */}
      <div className="flex-1 flex flex-col min-w-0 lg:pl-64">
        {/* Top Header */}
        <header className="sticky top-0 z-30 h-16 bg-white border-b border-slate-200/80 px-4 sm:px-6 lg:px-8 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="w-5 h-5" />
            </button>
            <h1 className="text-xl font-bold text-slate-900">{getPageTitle()}</h1>
          </div>

          <div className="flex items-center gap-3">
            <a
              href="/"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 transition"
            >
              <Store className="w-3.5 h-3.5" />
              <span>View Storefront</span>
            </a>
          </div>
        </header>

        {/* Page Content Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
