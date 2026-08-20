# Customer Storefront Architecture

## 1. Architectural Overview

The CommerceForge customer storefront in `frontend/src/features/storefront` delivers a performant, white-label shopping experience.

```
frontend/src/features/storefront/
├── api/
│   ├── storefront-api.ts        # Typed client for all storefront REST APIs
│   └── query-keys.ts            # TanStack Query keys factory
├── store/
│   └── cartStore.ts             # Local UI Zustand store (cart drawer, guest session)
├── components/
│   ├── ProductCard.tsx          # Catalog item card with rating & quick add
│   ├── GenericVariantSelector.tsx # Dynamic attribute selection (Size/Color or RAM/Storage)
│   ├── RecommendationCarousel.tsx # Multi-strategy recommendation sections
│   ├── RatingStars.tsx          # Accessible star rating display
│   └── PriceDisplay.tsx         # Multi-currency price formatting
├── layout/
│   ├── StorefrontLayout.tsx     # White-label header, sticky search, footer
│   ├── CartDrawer.tsx           # Slide-over cart drawer with live recalculation
│   └── ChatbotWidget.tsx        # Floating AI customer care assistant
└── pages/
    ├── HomePage.tsx             # Hero banner, category grid, recommendations
    ├── ShopPage.tsx             # Catalog browsing with filters, sorting, pagination
    ├── CategoryPage.tsx         # Category landing view with breadcrumbs
    ├── SearchResultsPage.tsx    # Live keyword search results
    ├── ProductDetailsPage.tsx   # Gallery, generic variant selector, view tracking
    ├── CartPage.tsx             # Full cart review with free shipping meter
    ├── CheckoutPage.tsx         # Shipping address form and delivery selector
    ├── PaymentPage.tsx          # Stripe, Paystack, COD gateway selector & verification
    ├── OrderConfirmationPage.tsx# Success receipt and consignment tracking
    ├── AccountDashboardPage.tsx # Customer profile overview
    ├── OrderHistoryPage.tsx     # Orders log with status badges
    ├── OrderDetailPage.tsx      # Order items, invoice, cancellation, refund modal
    ├── DeliveryTrackingPage.tsx # Milestone consignment tracking progress
    ├── RefundRequestsPage.tsx   # Customer return claims log
    ├── AddressesPage.tsx        # Saved shipping address book
    ├── CustomerSupportPage.tsx  # Help center, FAQ, support contacts
    ├── LoginPage.tsx            # Customer sign-in
    ├── RegisterPage.tsx         # Customer sign-up
    └── PasswordResetPage.tsx    # Password recovery
```

---

## 2. Dynamic White-Label Adaptability

Storefront components load configuration from `GET /api/v1/store/config/`:
- **Identity:** Store name, logo, support email, phone, and WhatsApp numbers.
- **Branding:** Primary `#hex` colors, font families, and header styling.
- **Gateways & Features:** Dynamic enablement of Stripe, Paystack, Cash on Delivery, and AI Chatbot.

---

## 3. Generic Attribute & Dynamic Variant Matching

The storefront supports any catalog vertical:
- **Clothing:** Size (S, M, L, XL), Color (Black, Navy), Material (Cotton, Wool).
- **Electronics:** RAM (16GB, 32GB), Storage (512GB, 1TB), Processor (M3, Intel i7).
- No hardcoded variant selectors exist on the frontend.
