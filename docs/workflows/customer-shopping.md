# Customer Shopping Journey & Storefront Workflows

## 1. End-to-End Shopping Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant Store as React Storefront (Vite)
    participant Backend as Django Backend API
    participant Gateway as Payment Gateway (Stripe / Paystack)

    Customer->>Store: Browse Catalog & Select Variants
    Store->>Backend: POST /api/v1/recommendations/views/track/
    Customer->>Store: Add item to Cart
    Store->>Backend: POST /api/v1/cart/items/add/
    Customer->>Store: Proceed to Checkout
    Store->>Backend: POST /api/v1/orders/checkout/ (Creates PENDING Order + Stock Reservation)
    Backend-->>Store: Return order_id & order_number
    Customer->>Store: Select Payment Gateway (Stripe/Paystack/COD)
    Store->>Backend: POST /api/v1/payments/initialize/
    Backend-->>Gateway: Initialize Checkout Session
    Store->>Backend: POST /api/v1/payments/verify/ (Server-to-Server Verification)
    Backend->>Backend: Transition order status to PAYMENT_CONFIRMED
    Backend-->>Store: Payment Successful
    Store-->>Customer: Render Order Confirmation & Consignment Tracking Link
```

---

## 2. Customer Post-Purchase Portal

1. **Order History:** Inspect past orders, download summaries, or cancel before processing.
2. **Delivery Tracking:** Enter tracking ID (`TRK-YYYYMMDD-XXXX`) to track live carrier checkpoints.
3. **Refund Claims:** Submit return requests with photos/reasons within the 30-day window.
4. **AI Customer Care:** Ask questions regarding orders, shipments, and return policies via the 24/7 floating assistant.
