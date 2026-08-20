# Frontend Architecture & Admin Console

## 1. Architectural Principles

CommerceForge frontend follows a modular, feature-oriented React architecture built on:
- **TypeScript & React (Vite):** Strict type safety and fast development bundling.
- **TanStack Query (React Query):** Authoritative management of all server state, automatic caching, query key factories, and optimistic/invalidation mutations.
- **Zustand:** Exclusively for local client UI state (sidebar collapse, auth session token storage). Server state is **never** duplicated in Zustand.
- **React Hook Form & Zod:** Type-safe form validation with zero hardcoded constraints.
- **Tailwind CSS:** Consistent design tokens, semantic status badge styles, accessible modals, and responsive data tables.

---

## 2. Feature Structure

```
frontend/src/
├── app/
│   ├── router.tsx          # Centralized route mapping with AdminRouteGuard
│   └── providers.tsx       # QueryClientProvider, BrowserRouter
├── features/
│   ├── auth/               # User session store, types, login actions
│   └── admin/              # Comprehensive white-label backoffice
│       ├── api/            # adminApi & query-keys factory
│       ├── auth/           # useAdminPermissions & PermissionGuard
│       ├── components/     # DataTable, Modal, StatusBadge, StatCard
│       ├── layout/         # AdminLayout (Sidebar, Top Header)
│       └── pages/          # Dashboard, Products, Categories, Attributes,
│                           # Inventory, Orders, Payments, Refunds,
│                           # Deliveries, Support, Staff, Roles, Notifications,
│                           # Settings, Analytics
└── services/
    └── api-client.ts       # Axios instance with Bearer JWT interceptor
```

---

## 3. Generic Attribute & Dynamic Variant System

CommerceForge avoids apparel-specific hardcoding (e.g. `size`, `color`) on product forms.

```mermaid
graph TD
    Attr[Generic Attribute e.g. RAM, Storage or Size, Color] --> Val[Attribute Values e.g. 16GB, 512GB or S, M, L]
    Val --> Var[Product Variant e.g. LAPTOP-16GB-512GB]
    Var --> Inv[Inventory Stock Item]
```

Admins can configure products for any vertical (Apparel, Electronics, Food, Automotive) without changing frontend code.

---

## 4. Authorization & RBAC Matrix

Routes and UI action buttons inspect `user.roles` and `user.permissions` via `useAdminPermissions()` and `<PermissionGuard>`:

| Role | Permitted Domains |
|---|---|
| `SUPER_ADMIN` | Full unrestricted access to all modules, staff, settings |
| `STORE_ADMIN` | Catalog, inventory, orders, refunds, shipments, settings |
| `MANAGER` | Catalog, inventory, orders, customer support |
| `INVENTORY_MANAGER` | Catalog viewing, inventory adjustments |
| `CUSTOMER_CARE` | Orders inspection, refund reviews, support ticket resolution |
