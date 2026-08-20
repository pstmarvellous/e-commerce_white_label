# Checkout Workflow & Transactional Architecture

## 1. Overview

The checkout service in `apps.orders.services.create_checkout_order` is a mission-critical transactional boundary designed to guarantee atomicity, live pricing recalculation, inventory allocation, and order snapshot immutability.

---

## 2. Checkout Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant CheckoutAPI as POST /api/v1/orders/checkout/
    participant Cart as apps.cart
    participant Catalog as apps.catalog
    participant Inventory as apps.inventory
    participant Orders as apps.orders
    participant DB as PostgreSQL (Tx)

    Customer->>CheckoutAPI: Submit shipping, delivery & payment selection
    Note over CheckoutAPI,DB: BEGIN transaction.atomic()
    CheckoutAPI->>Cart: Validate active cart has items
    CheckoutAPI->>Catalog: Re-query live effective prices & active status
    CheckoutAPI->>Inventory: Acquire row locks & bulk reserve stock
    alt Insufficient Stock / Inactive Product
        Inventory-->>CheckoutAPI: InsufficientStockError
        Note over CheckoutAPI,DB: ROLLBACK Transaction
        CheckoutAPI-->>Customer: 400 Bad Request (Stock error)
    else Stock Reserved Successfully
        CheckoutAPI->>Orders: Create Order (Status: PENDING / PAYMENT_PENDING)
        CheckoutAPI->>Orders: Create OrderItem records (Immutable historical snapshots)
        CheckoutAPI->>Orders: Log initial OrderStatusHistory
        CheckoutAPI->>Cart: Deactivate Cart (is_active = False)
        CheckoutAPI->>DB: Register post_commit callbacks via transaction.on_commit
        Note over CheckoutAPI,DB: COMMIT Transaction
        DB-->>Customer: 201 Created (Order detail payload)
    end
```

---

## 3. Core Checkout Guarantees

### 3.1 Live Price Recalculation
Cart prices are preview values and non-authoritative. At checkout initiation:
- Live product and variant prices are queried directly from the catalog.
- Line totals, shipping costs based on `DeliveryOption`, taxes, and order subtotals are recalculated before saving.

### 3.2 Pessimistic Inventory Hold
- `bulk_reserve_stock` executes row-level locking (`SELECT ... FOR UPDATE`) in deterministic sorted order (by UUID) to prevent concurrency race conditions and deadlocks.
- Reserved stock is linked to each `OrderItem` via `inventory_reservation`.

### 3.3 Post-Commit Event Dispatching
To ensure external side effects (e.g. sending confirmation emails, WhatsApp notifications, triggering payment gateways) never execute on rolled-back transactions, all external notifications are scheduled strictly using `transaction.on_commit()`.

---

## 4. REST API Contract

### Initiate Checkout
- **Method:** `POST`
- **Path:** `/api/v1/orders/checkout/`
- **Request Body:**
```json
{
  "cart_id": "93b0f51c-8e43-4e4b-a253-157945d8b76c",
  "customer_email": "jane@example.com",
  "customer_phone": "+1234567890",
  "shipping_address": {
    "full_name": "Jane Doe",
    "phone_number": "+1234567890",
    "street_address_1": "742 Evergreen Terrace",
    "street_address_2": "",
    "city": "Springfield",
    "state_or_province": "OR",
    "postal_code": "97477",
    "country": "United States"
  },
  "delivery_option": "STANDARD",
  "payment_method": "CARD",
  "notes": "Please leave package at the front porch."
}
```

- **Response (`201 Created`):**
```json
{
  "success": true,
  "message": "Order created successfully.",
  "data": {
    "id": "71321db8-4061-4601-9ac6-02e20b336780",
    "order_number": "ORD-20260820-A1B2C3",
    "customer_email": "jane@example.com",
    "customer_phone": "+1234567890",
    "status": "PAYMENT_PENDING",
    "currency": "USD",
    "subtotal": "80.00",
    "shipping_cost": "5.00",
    "tax_amount": "0.00",
    "discount_amount": "0.00",
    "total_amount": "85.00",
    "payment_method": "CARD",
    "delivery_option": "STANDARD",
    "shipping_address_snapshot": { ... },
    "is_paid": false,
    "is_cancellable_by_customer": true,
    "total_quantity": 1,
    "items": [
      {
        "id": "ef23b019-3382-411a-8e2b-10aa18663801",
        "product_name": "Denim Jacket",
        "product_sku": "DJ-01",
        "variant_name": "Medium",
        "variant_sku": "DJ-01-M",
        "variant_attributes_snapshot": [
          {
            "attribute_name": "Size",
            "attribute_code": "size",
            "value": "M",
            "display_value": "Medium"
          }
        ],
        "unit_price": "80.00",
        "quantity": 1,
        "line_total": "80.00"
      }
    ],
    "created_at": "2026-08-20T21:15:00Z"
  }
}
```
