# CommerceForge: Granular Implementation Backlog

This backlog breaks down all phases into small, independently testable tasks following the architectural principles of **CommerceForge**.

---

## Phase 0 — Foundation & Infrastructure

### TASK-001: Monorepo Scaffolding & Core Architecture Foundation
- **Description:** Initialize repository structure, root documentation (`README.md`, `ARCHITECTURE.md`, `AGENTS.md`, `DEVELOPMENT.md`, `SECURITY.md`, `API.md`), `.env.example`, `.gitignore`, `Makefile`, and Docker Compose definitions.
- **Dependencies:** None
- **Backend Changes:** Base project structure, `pyproject.toml`, `requirements/*.txt`.
- **Frontend Changes:** Vite React TypeScript initialization, `package.json`, `tsconfig.json`.
- **Database Changes:** None.
- **Tests Required:** None.
- **Definition of Done:** Repository files created and valid.

### TASK-002: Django Base Configuration, Health Check & Custom User Model
- **Description:** Configure Django settings (`base.py`, `development.py`, `production.py`, `test.py`), custom exception handler, standard envelope pagination, `/api/v1/health/` endpoint, and custom `User` model.
- **Dependencies:** TASK-001
- **Backend Changes:** `backend/config/`, `backend/apps/common/`, `backend/apps/accounts/models.py`.
- **Frontend Changes:** None.
- **Database Changes:** Initial migration for `User`, `CustomerProfile`, `Address`.
- **Tests Required:** `test_health.py`, `test_user_model.py`.
- **Definition of Done:** Django boots, connects to PostgreSQL, and health check returns 200 OK.

---

## Phase 1 — Authentication

### TASK-003: User Registration & Email Verification Service
- **Description:** Implement customer registration endpoint (`POST /api/v1/auth/register/`), email token verification service, and profile creation.
- **Dependencies:** TASK-002
- **Backend Changes:** `apps/accounts/services.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** Email verification token model.
- **Tests Required:** Unit tests for registration service, positive/negative API tests for `/auth/register/` and `/auth/verify-email/`.
- **Definition of Done:** New users can register and verify accounts via token.

### TASK-004: JWT Authentication, Token Refresh & Blacklist Logout
- **Description:** Implement SimpleJWT login, token refresh, and blacklist logout endpoints with proper error envelopes.
- **Dependencies:** TASK-003
- **Backend Changes:** `apps/accounts/views.py`, `urls.py`, `serializers.py`.
- **Frontend Changes:** None.
- **Database Changes:** JWT Blacklist tables.
- **Tests Required:** Login with valid/invalid credentials, token refresh with expired/valid tokens, logout blacklisting.
- **Definition of Done:** Full JWT authentication lifecycle operational.

### TASK-005: Password Reset Workflow
- **Description:** Implement secure password reset request (`POST /api/v1/auth/password-reset/`) and reset confirmation (`POST /api/v1/auth/password-reset/confirm/`).
- **Dependencies:** TASK-004
- **Backend Changes:** `apps/accounts/services.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** Password reset token model.
- **Tests Required:** Password reset request, invalid token rejection, password update verification.
- **Definition of Done:** Users can reset passwords securely.

---

## Phase 2 — Role-Based Access Control (RBAC)

### TASK-006: Roles & Permissions Model & Engine
- **Description:** Create Role and Permission models (`SUPER_ADMIN`, `STORE_ADMIN`, `MANAGER`, `CUSTOMER_CARE`, `INVENTORY_MANAGER`, `CUSTOMER`) and permission evaluation helpers.
- **Dependencies:** TASK-004
- **Backend Changes:** `apps/authorization/models.py`, `services.py`, `selectors.py`, `permissions.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Role`, `Permission`, `UserRole` tables.
- **Tests Required:** Permission evaluation unit tests, role assignment tests.
- **Definition of Done:** Users can be assigned roles and permissions evaluated correctly.

### TASK-007: API Authorization Permission Classes & Protections
- **Description:** Implement DRF permission classes (`IsSuperAdmin`, `IsStoreAdmin`, `CanManageProducts`, `CanProcessRefunds`, `IsOwnerOrAdmin`) and apply to protected routes.
- **Dependencies:** TASK-006
- **Backend Changes:** `apps/authorization/permissions.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Permission denial (403) and authorization success (200) tests for role-guarded endpoints.
- **Definition of Done:** Unauthorized users cannot access protected operations.

---

## Phase 3 — Store Configuration & White-Labeling

### TASK-008: Store Settings Model & Admin Management
- **Description:** Implement singleton `StoreSettings` model (name, logo, favicon, primary/secondary colors, currency, timezone, support contacts, payment & delivery toggles).
- **Dependencies:** TASK-007
- **Backend Changes:** `apps/store/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `StoreSettings`, `BrandingSettings`, `DeliverySettings` tables.
- **Tests Required:** Store settings update service tests, singleton constraint tests.
- **Definition of Done:** Store configuration manageable by Store Admins.

### TASK-009: Public Store Configuration API
- **Description:** Expose `GET /api/v1/store/config/` returning public branding and feature flags without exposing private credentials.
- **Dependencies:** TASK-008
- **Backend Changes:** `apps/store/views.py`, `serializers.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** API test verifying public fields returned and secrets excluded.
- **Definition of Done:** Frontend can fetch public store configuration anonymously.

---

## Phase 4 — Product Catalog

### TASK-010: Hierarchical Category Model & API
- **Description:** Implement `Category` model with self-referencing `parent_category`, slug generation, and hierarchical tree query selector.
- **Dependencies:** TASK-008
- **Backend Changes:** `apps/catalog/models.py`, `selectors.py`, `services.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Category` table.
- **Tests Required:** Category tree retrieval tests, cycle prevention tests, CRUD API tests.
- **Definition of Done:** Categories manageable with nested subcategories.

### TASK-011: Generic Product Attributes & Variant Architecture
- **Description:** Implement `Product`, `ProductAttribute`, `ProductAttributeValue`, `ProductVariant`, `VariantAttributeValue`, and `ProductImage` models.
- **Dependencies:** TASK-010
- **Backend Changes:** `apps/catalog/models.py`, `services.py`, `selectors.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Product`, `ProductAttribute`, `ProductAttributeValue`, `ProductVariant`, `VariantAttributeValue`, `ProductImage` tables.
- **Tests Required:** Variant generation service tests, attribute value combination integrity tests.
- **Definition of Done:** Generic attributes and variants can represent clothing, electronics, or other retail items.

### TASK-012: Product Catalog Browsing, Filtering, Search & Pagination
- **Description:** Implement `GET /api/v1/products/` with filtering by category, price range, attributes, text search, and pagination.
- **Dependencies:** TASK-011
- **Backend Changes:** `apps/catalog/views.py`, `serializers.py`, `selectors.py`, `filters.py`.
- **Frontend Changes:** None.
- **Database Changes:** Full-text search / database indices.
- **Tests Required:** Filtering, sorting, searching, and pagination integration tests.
- **Definition of Done:** Fast, filtered catalog queries returning standardized JSON envelopes.

---

## Phase 5 — Inventory Management

### TASK-013: Inventory Tracking & Stock Adjustment Engine
- **Description:** Implement `Inventory` model (`quantity`, `reserved_quantity`, computed `available_quantity`, `low_stock_threshold`) and stock adjustment services with audit logging.
- **Dependencies:** TASK-011
- **Backend Changes:** `apps/inventory/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Inventory`, `InventoryAuditLog` tables.
- **Tests Required:** Available quantity computation, stock addition/subtraction services, audit trail creation.
- **Definition of Done:** Stock quantities tracked accurately per variant.

### TASK-014: Concurrency-Safe Stock Reservation & Release Workflows
- **Description:** Implement `reserve_stock()` and `release_stock()` services using `select_for_update()` inside database transactions, with Celery background task for reservation timeout expiry.
- **Dependencies:** TASK-013
- **Backend Changes:** `apps/inventory/services.py`, `tasks.py`.
- **Frontend Changes:** None.
- **Database Changes:** `StockReservation` table.
- **Tests Required:** Concurrent reservation simulation tests (preventing overselling), timeout expiry test.
- **Definition of Done:** Zero overselling under concurrent requests; expired reservations automatically released.

---

## Phase 6 — Shopping Cart

### TASK-015: Anonymous Guest Cart & Authenticated User Cart
- **Description:** Implement cart sessions for guests (via cookie/token) and persistent database carts for authenticated users.
- **Dependencies:** TASK-011
- **Backend Changes:** `apps/cart/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Cart`, `CartItem` tables.
- **Tests Required:** Add/update/remove items from guest cart and user cart, quantity validation against inventory.
- **Definition of Done:** Items can be added, updated, and removed from carts.

### TASK-016: Cart Merging on User Login
- **Description:** Implement `merge_guest_cart_to_user()` service invoked during user login/authentication.
- **Dependencies:** TASK-015, TASK-004
- **Backend Changes:** `apps/cart/services.py`, `apps/accounts/views.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Guest cart merged into empty user cart, merged into existing user cart with duplicate items consolidated.
- **Definition of Done:** Guest cart seamlessly transfers to authenticated user on login.

---

## Phase 7 — Checkout & Order Management

### TASK-017: Checkout Pipeline & Order Creation
- **Description:** Implement checkout service converting cart to `Order`, snapshotting immutable item pricing, and reserving stock.
- **Dependencies:** TASK-014, TASK-016
- **Backend Changes:** `apps/orders/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Order`, `OrderItem`, `OrderAddressSnapshot` tables.
- **Tests Required:** Order creation with pricing snapshots, stock reservation on checkout, out-of-stock validation.
- **Definition of Done:** Orders created in `PENDING` status with locked prices and reserved stock.

### TASK-018: Order State Machine & Lifecycle Transitions
- **Description:** Implement state machine transitions (`PENDING` $\rightarrow$ `PAYMENT_CONFIRMED` $\rightarrow$ `PROCESSING` $\rightarrow$ `SHIPPED` $\rightarrow$ `DELIVERED`, `CANCELLED`, `REFUNDED`) with validation rules.
- **Dependencies:** TASK-017
- **Backend Changes:** `apps/orders/services.py`, `constants.py`, `exceptions.py`.
- **Frontend Changes:** None.
- **Database Changes:** `OrderStatusHistory` table.
- **Tests Required:** Valid state transitions, invalid transition rejections, cancellation stock release tests.
- **Definition of Done:** Order states transition strictly according to business rules.

---

## Phase 8 — Payment Integrations

### TASK-019: Payment Provider Abstraction Layer & Models
- **Description:** Define `PaymentProvider` abstract interface and `Payment` entity tracking transaction references, amounts, and statuses.
- **Dependencies:** TASK-017
- **Backend Changes:** `apps/payments/models.py`, `providers/base.py`, `services.py`, `selectors.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Payment`, `WebhookEventLog` tables.
- **Tests Required:** Abstract interface compliance tests, payment record creation.
- **Definition of Done:** Core orders domain fully decoupled from payment providers.

### TASK-020: Paystack Payment Initialization & Webhook Handler
- **Description:** Implement `PaystackProvider` with transaction initialization, webhook HMAC SHA512 signature verification, and idempotent event processing.
- **Dependencies:** TASK-019
- **Backend Changes:** `apps/payments/providers/paystack.py`, `views.py`, `services.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Paystack signature verification tests, idempotent webhook replay tests, order status transition tests.
- **Definition of Done:** Valid Paystack webhooks confirm orders and finalize stock; duplicate events safely ignored.

### TASK-021: Stripe Payment Intent & Webhook Handler
- **Description:** Implement `StripeProvider` with `PaymentIntent` creation, webhook signature verification (`Stripe-Signature`), and order settlement.
- **Dependencies:** TASK-019
- **Backend Changes:** `apps/payments/providers/stripe.py`, `views.py`, `services.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Stripe webhook signature checks, payment intent success handling.
- **Definition of Done:** Stripe checkout seamlessly confirms orders.

### TASK-022: Cash on Delivery (COD) Workflow
- **Description:** Implement `CashOnDeliveryProvider` and administrative payment settlement upon delivery.
- **Dependencies:** TASK-019
- **Backend Changes:** `apps/payments/providers/cod.py`, `services.py`, `views.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** COD order placement, admin payment confirmation upon delivery.
- **Definition of Done:** COD orders supported based on store settings.

---

## Phase 9 — Delivery & Logistics

### TASK-023: Shipment Creation & Carrier Tracking
- **Description:** Implement `Shipment` and `DeliveryEvent` models, carrier assignment, and tracking number generation.
- **Dependencies:** TASK-018
- **Backend Changes:** `apps/delivery/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Shipment`, `DeliveryEvent` tables.
- **Tests Required:** Shipment creation tests, delivery event recording, timeline generation.
- **Definition of Done:** Shipments tracked with timestamped milestone events.

### TASK-024: Public & Customer Tracking API
- **Description:** Expose `GET /api/v1/shipments/{tracking_number}/` returning delivery timeline.
- **Dependencies:** TASK-023
- **Backend Changes:** `apps/delivery/views.py`, `serializers.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Public tracking endpoint tests with valid/invalid tracking numbers.
- **Definition of Done:** Customers can view shipping progress timeline without authentication if tracking number matches.

---

## Phase 10 — Refunds & Returns

### TASK-025: Customer Refund Requests & Admin Review Workflow
- **Description:** Implement customer refund submission (`POST /api/v1/refunds/`), administrative review (`APPROVE`, `REJECT`), and audit logging.
- **Dependencies:** TASK-018, TASK-019
- **Backend Changes:** `apps/refunds/models.py`, `services.py`, `selectors.py`, `serializers.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `RefundRequest`, `RefundAuditLog` tables.
- **Tests Required:** Refund creation validation, admin approval/rejection permissions, audit trail verification.
- **Definition of Done:** Full refund request lifecycle manageable with audit history.

### TASK-026: Automated Payment Gateway Refund Execution
- **Description:** Implement automated refund dispatch via `PaymentProvider` (`PaystackProvider.refund_payment`, `StripeProvider.refund_payment`) and stock return logic.
- **Dependencies:** TASK-025, TASK-020, TASK-021
- **Backend Changes:** `apps/refunds/services.py`, `apps/payments/providers/`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Gateway refund dispatch mock tests, inventory restoration on approved return.
- **Definition of Done:** Approved refunds initiate gateway returns and optionally restock items.

---

## Phase 11 — Notifications & WhatsApp

### TASK-027: Event-Driven Notification Engine
- **Description:** Implement `Notification` model and generic `emit_event()` dispatcher distributing events to Email, WhatsApp, and In-App channels.
- **Dependencies:** TASK-008
- **Backend Changes:** `apps/notifications/models.py`, `services.py`, `tasks.py`, `selectors.py`.
- **Frontend Changes:** None.
- **Database Changes:** `Notification`, `NotificationPreference` tables.
- **Tests Required:** Event emission tests, channel routing tests.
- **Definition of Done:** System events asynchronously trigger notification jobs.

### TASK-028: Asynchronous WhatsApp Business API Provider
- **Description:** Implement WhatsApp provider sending transactional template messages (`ORDER_CREATED`, `PAYMENT_CONFIRMED`, `OUT_FOR_DELIVERY`) via Celery with retry policies.
- **Dependencies:** TASK-027
- **Backend Changes:** `apps/whatsapp/services.py`, `tasks.py`, `providers/whatsapp.py`.
- **Frontend Changes:** None.
- **Database Changes:** `WhatsAppMessageLog` table.
- **Tests Required:** Template formatting tests, Celery worker mock delivery tests, retry on failure.
- **Definition of Done:** WhatsApp notifications sent reliably in the background.

---

## Phase 12 — Rule-Based Recommendations

### TASK-029: Product Recommendation Strategies
- **Description:** Implement recommendation engine with strategies for `Similar Products`, `Frequently Bought Together`, `Recently Viewed`, and `Popular Products`.
- **Dependencies:** TASK-011, TASK-017
- **Backend Changes:** `apps/recommendations/services.py`, `selectors.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `ProductViewLog` table.
- **Tests Required:** Similar category recommendation tests, co-purchase calculation tests.
- **Definition of Done:** Recommended products returned efficiently via `/api/v1/recommendations/`.

---

## Phase 13 — Customer Care Chatbot

### TASK-030: Hybrid Tool-Assisted Support Chatbot Engine
- **Description:** Implement chat session model, intent parsing, controlled tool dispatcher (`get_order_status`, `search_products`, `get_store_policy`), and human agent handoff.
- **Dependencies:** TASK-012, TASK-018, TASK-023
- **Backend Changes:** `apps/chatbot/models.py`, `services.py`, `tools.py`, `views.py`, `urls.py`.
- **Frontend Changes:** None.
- **Database Changes:** `ChatSession`, `ChatMessage`, `SupportTicket` tables.
- **Tests Required:** Tool execution sandboxing tests, human handoff ticket creation tests.
- **Definition of Done:** Chatbot responds using validated tools and escalates to human agents when needed.

---

## Phase 14 — Admin Frontend Console

### TASK-031: Admin Layout, Navigation & Authentication
- **Description:** Build Admin layout shell, sidebar navigation, role-guarded routes, and authentication state sync.
- **Dependencies:** TASK-007, TASK-009
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/admin/components/AdminLayout.tsx`, `AdminSidebar.tsx`, `ProtectedRoute.tsx`.
- **Database Changes:** None.
- **Tests Required:** Protected route rendering tests, navigation active states.
- **Definition of Done:** Admin portal accessible only by authorized staff roles.

### TASK-032: Admin Catalog, Inventory & Store Settings Management
- **Description:** Build product/variant management screens, inventory adjustment tables, and white-label store configuration form.
- **Dependencies:** TASK-031, TASK-011, TASK-013, TASK-008
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/admin/pages/ProductsPage.tsx`, `InventoryPage.tsx`, `StoreSettingsPage.tsx`.
- **Database Changes:** None.
- **Tests Required:** Form submission tests, TanStack Query mutation tests.
- **Definition of Done:** Admins can manage catalog, stock levels, and store branding.

### TASK-033: Admin Orders, Deliveries, Refunds & Analytics Dashboard
- **Description:** Build order processing tables, status transition actions, shipment generator, refund approval modal, and metrics dashboard.
- **Dependencies:** TASK-032, TASK-018, TASK-023, TASK-025
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/admin/pages/OrdersPage.tsx`, `DeliveriesPage.tsx`, `RefundsPage.tsx`, `DashboardPage.tsx`.
- **Database Changes:** None.
- **Tests Required:** Status transition triggers, refund review action tests.
- **Definition of Done:** Admins can fulfill orders, create shipments, and review refunds.

---

## Phase 15 — Customer Storefront

### TASK-034: Storefront Layout, Navigation & Dynamic Branding
- **Description:** Build customer storefront header, footer, dynamic logo/color injection from store config, and category mega-menu.
- **Dependencies:** TASK-009, TASK-010
- **Backend Changes:** None.
- **Frontend Changes:** `src/components/layout/Header.tsx`, `Footer.tsx`, `src/features/store/DynamicTheme.tsx`.
- **Database Changes:** None.
- **Tests Required:** Dynamic theme CSS variable injection tests.
- **Definition of Done:** Storefront automatically adapts to configured store branding.

### TASK-035: Product Catalog Browsing, Search & Product Details
- **Description:** Build product grid with attribute filters, search bar, product details page with generic variant selectors (Size/Color or Storage/RAM), and image gallery.
- **Dependencies:** TASK-034, TASK-012
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/products/pages/ProductListPage.tsx`, `ProductDetailPage.tsx`, `VariantSelector.tsx`.
- **Database Changes:** None.
- **Tests Required:** Variant selection price update tests, filter interaction tests.
- **Definition of Done:** Customers can browse, filter, select variants, and view product details.

### TASK-036: Cart Drawer, Checkout Stepper & Payment Integration
- **Description:** Build interactive cart slide-over drawer, multi-step checkout form (Address, Shipping, Payment method), and Paystack/Stripe checkout elements.
- **Dependencies:** TASK-035, TASK-015, TASK-017, TASK-020, TASK-021
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/cart/CartDrawer.tsx`, `src/features/checkout/CheckoutPage.tsx`, `PaymentForm.tsx`.
- **Database Changes:** None.
- **Tests Required:** Cart item quantity mutation tests, checkout step validation tests.
- **Definition of Done:** Customers can add items to cart and complete checkout.

### TASK-037: Customer Account, Order History, Tracking & Support Chat
- **Description:** Build customer dashboard, order history, live shipment timeline tracker, refund request form, and floating support chat widget.
- **Dependencies:** TASK-036, TASK-024, TASK-025, TASK-030
- **Backend Changes:** None.
- **Frontend Changes:** `src/features/account/OrderHistoryPage.tsx`, `OrderTrackingPage.tsx`, `src/features/chatbot/ChatWidget.tsx`.
- **Database Changes:** None.
- **Tests Required:** Tracking timeline rendering tests, chat widget interaction tests.
- **Definition of Done:** Customers can view past orders, track deliveries, request refunds, and chat with AI support.

---

## Phase 16 — Integration & End-to-End Testing

### TASK-038: Full Checkout, Payment & Inventory E2E Test Suite
- **Description:** Comprehensive integration test simulating guest add-to-cart, login merge, checkout reservation, webhook confirmation, inventory deduction, and WhatsApp notification dispatch.
- **Dependencies:** TASK-001 through TASK-037
- **Backend Changes:** `backend/tests/e2e/test_checkout_flow.py`.
- **Frontend Changes:** None.
- **Database Changes:** None.
- **Tests Required:** Full E2E checkout, payment webhook, inventory allocation, and notification assertions.
- **Definition of Done:** 100% green test suite across the complete e-commerce lifecycle.

---

## Phase 17 — Production Hardening & CI/CD

### TASK-039: Security Audit, Rate Limiting & Production Docker Configuration
- **Description:** Configure DRF rate throttling, security headers (CSP, HSTS), Nginx production caching/compression, and GitHub Actions CI workflow.
- **Dependencies:** TASK-038
- **Backend Changes:** `backend/config/settings/production.py`, `infrastructure/nginx/nginx.conf`.
- **Frontend Changes:** Production build optimizations.
- **Database Changes:** Production indexing & migration verification.
- **Tests Required:** Security header check, rate limiting test, Docker production build verification.
- **Definition of Done:** Production-ready containerized deployment passing all CI checks.
