import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';

// Admin Imports
import { AdminRouteGuard } from '../features/admin/auth/AdminRouteGuard';
import { AdminLayout } from '../features/admin/layout/AdminLayout';
import { AdminLoginPage } from '../features/admin/pages/AdminLoginPage';
import { DashboardPage } from '../features/admin/pages/DashboardPage';
import { ProductsPage } from '../features/admin/pages/ProductsPage';
import { CategoriesPage } from '../features/admin/pages/CategoriesPage';
import { AttributesPage } from '../features/admin/pages/AttributesPage';
import { InventoryPage } from '../features/admin/pages/InventoryPage';
import { OrdersPage } from '../features/admin/pages/OrdersPage';
import { PaymentsPage } from '../features/admin/pages/PaymentsPage';
import { RefundsPage } from '../features/admin/pages/RefundsPage';
import { DeliveriesPage } from '../features/admin/pages/DeliveriesPage';
import { CustomersPage } from '../features/admin/pages/CustomersPage';
import { SupportTicketsPage } from '../features/admin/pages/SupportTicketsPage';
import { StaffPage } from '../features/admin/pages/StaffPage';
import { RolesPage } from '../features/admin/pages/RolesPage';
import { NotificationsPage } from '../features/admin/pages/NotificationsPage';
import { StoreSettingsPage } from '../features/admin/pages/StoreSettingsPage';
import { AnalyticsPage } from '../features/admin/pages/AnalyticsPage';

// Storefront Imports
import { StorefrontLayout } from '../features/storefront/layout/StorefrontLayout';
import { HomePage } from '../features/storefront/pages/HomePage';
import { ShopPage } from '../features/storefront/pages/ShopPage';
import { CategoryPage } from '../features/storefront/pages/CategoryPage';
import { SearchResultsPage } from '../features/storefront/pages/SearchResultsPage';
import { ProductDetailsPage } from '../features/storefront/pages/ProductDetailsPage';
import { CartPage } from '../features/storefront/pages/CartPage';
import { CheckoutPage } from '../features/storefront/pages/CheckoutPage';
import { PaymentPage } from '../features/storefront/pages/PaymentPage';
import { OrderConfirmationPage } from '../features/storefront/pages/OrderConfirmationPage';
import { AccountDashboardPage } from '../features/storefront/pages/AccountDashboardPage';
import { OrderHistoryPage } from '../features/storefront/pages/OrderHistoryPage';
import { OrderDetailPage } from '../features/storefront/pages/OrderDetailPage';
import { DeliveryTrackingPage } from '../features/storefront/pages/DeliveryTrackingPage';
import { RefundRequestsPage } from '../features/storefront/pages/RefundRequestsPage';
import { AddressesPage } from '../features/storefront/pages/AddressesPage';
import { CustomerSupportPage } from '../features/storefront/pages/CustomerSupportPage';
import { LoginPage } from '../features/storefront/pages/LoginPage';
import { RegisterPage } from '../features/storefront/pages/RegisterPage';
import { PasswordResetPage } from '../features/storefront/pages/PasswordResetPage';

export const AppRouter: React.FC = () => {
  return (
    <Routes>
      {/* Customer Storefront Shell Routes */}
      <Route path="/" element={<StorefrontLayout />}>
        <Route index element={<HomePage />} />
        <Route path="shop" element={<ShopPage />} />
        <Route path="categories" element={<ShopPage />} />
        <Route path="category/:slug" element={<CategoryPage />} />
        <Route path="search" element={<SearchResultsPage />} />
        <Route path="product/:idOrSlug" element={<ProductDetailsPage />} />
        <Route path="cart" element={<CartPage />} />
        <Route path="checkout" element={<CheckoutPage />} />
        <Route path="payment/:orderId" element={<PaymentPage />} />
        <Route path="order-confirmation/:orderId" element={<OrderConfirmationPage />} />
        <Route path="tracking/:trackingNumber" element={<DeliveryTrackingPage />} />
        <Route path="tracking" element={<DeliveryTrackingPage />} />
        <Route path="support" element={<CustomerSupportPage />} />

        {/* Customer Account & Auth */}
        <Route path="account" element={<AccountDashboardPage />} />
        <Route path="account/orders" element={<OrderHistoryPage />} />
        <Route path="account/orders/:id" element={<OrderDetailPage />} />
        <Route path="account/refunds" element={<RefundRequestsPage />} />
        <Route path="account/addresses" element={<AddressesPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route path="password-reset" element={<PasswordResetPage />} />
      </Route>

      {/* Admin Backoffice Console */}
      <Route path="/admin/login" element={<AdminLoginPage />} />
      <Route
        path="/admin"
        element={
          <AdminRouteGuard>
            <AdminLayout />
          </AdminRouteGuard>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="products" element={<ProductsPage />} />
        <Route path="categories" element={<CategoriesPage />} />
        <Route path="attributes" element={<AttributesPage />} />
        <Route path="inventory" element={<InventoryPage />} />
        <Route path="orders" element={<OrdersPage />} />
        <Route path="payments" element={<PaymentsPage />} />
        <Route path="refunds" element={<RefundsPage />} />
        <Route path="deliveries" element={<DeliveriesPage />} />
        <Route path="customers" element={<CustomersPage />} />
        <Route path="support" element={<SupportTicketsPage />} />
        <Route path="staff" element={<StaffPage />} />
        <Route path="roles" element={<RolesPage />} />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route path="settings" element={<StoreSettingsPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
      </Route>

      {/* Wildcard Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};
