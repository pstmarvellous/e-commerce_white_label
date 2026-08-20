# Order Management & State Machine Workflow

## 1. State Machine & Transition Rules

CommerceForge enforces explicit, audited state transitions across the order lifecycle. Arbitrary state jumps are strictly prohibited and raise `InvalidOrderStateTransitionError`.

```mermaid
stateDiagram-v2
    [*] --> PENDING: Checkout (Cash/Transfer)
    [*] --> PAYMENT_PENDING: Checkout (Card/Gateway)
    PENDING --> PAYMENT_PENDING: Payment Initiated
    PENDING --> PAYMENT_CONFIRMED: Payment Verified
    PAYMENT_PENDING --> PAYMENT_CONFIRMED: Gateway Webhook Verified
    PAYMENT_CONFIRMED --> PROCESSING: Order Queued for Fulfillment
    PROCESSING --> PACKED: Items Picked & Packed
    PACKED --> SHIPPED: Carrier Dispatched
    SHIPPED --> OUT_FOR_DELIVERY: Local Courier Delivery
    SHIPPED --> DELIVERED: Confirmed Delivery
    OUT_FOR_DELIVERY --> DELIVERED: Customer Signature
    PENDING --> CANCELLED: Cancelled by User/Admin
    PAYMENT_PENDING --> CANCELLED: Cancelled / Expired
    PAYMENT_CONFIRMED --> CANCELLED: Cancelled by Admin
    PROCESSING --> CANCELLED: Cancelled by Admin
    PACKED --> CANCELLED: Cancelled by Admin
    PENDING --> FAILED: Payment Failure / Expired
    PAYMENT_PENDING --> FAILED: Payment Expired
    DELIVERED --> [*]: Terminal
    CANCELLED --> [*]: Terminal
    FAILED --> [*]: Terminal
```

---

## 2. Order Item Immutability & Snapshots

Historical orders must remain completely accurate regardless of future product updates, renames, SKU edits, price increases, or soft-deletions.

Each `OrderItem` contains frozen snapshot columns:
- `product_name`: Title at time of checkout.
- `product_sku`: Product SKU at time of checkout.
- `variant_name` & `variant_sku`: Variant identifiers at time of checkout.
- `variant_attributes_snapshot`: JSON structure containing all selected attributes (e.g. `[{"attribute_name": "Size", "value": "10.5"}]`).
- `unit_price`: Authoritative unit price at time of checkout.
- `line_total`: Computed line total.

---

## 3. Order Cancellation & Inventory Restocking Rules

When an order is cancelled:

| Order Status at Cancellation | Payment State | Inventory Action | Refund Requirement |
| :--- | :--- | :--- | :--- |
| `PENDING`, `PAYMENT_PENDING` | Unpaid | **Release Reservation:** Calls `release_reservation()`. Stock immediately returns to available pool. | None |
| `PAYMENT_CONFIRMED`, `PROCESSING`, `PACKED` | Paid | **Restock Physical Inventory:** Calls `increase_stock()`. Adds physical quantity back to warehouse. | Dispatches refund request via payments/refunds domain. |
| `SHIPPED`, `DELIVERED` | Paid | Non-cancellable directly. Must proceed through formal Returns & Refunds RMA flow. | Processed via RMA return inspection. |

---

## 4. Administrative & Customer Order API Reference

### 4.1 Customer Order APIs (Requires Authentication)
- `GET /api/v1/orders/` - List authenticated user's order history.
- `GET /api/v1/orders/{order_number_or_id}/` - Order detail including line items and status history.
- `POST /api/v1/orders/{order_number_or_id}/cancel/` - Cancel order (allowed for `PENDING`, `PAYMENT_PENDING`, `PAYMENT_CONFIRMED`).

### 4.2 Admin Order APIs (Requires `CanManageOrders`)
- `GET /api/v1/orders/admin/list/` - List all store orders (supports `?status=` and `?search=` filters).
- `GET /api/v1/orders/admin/{order_id}/` - Full admin view with complete audit history.
- `POST /api/v1/orders/admin/{order_id}/transition/` - Advance order status via state machine (`{"to_status": "PROCESSING", "reason": "..."}`).
- `POST /api/v1/orders/admin/{order_id}/cancel/` - Administrative cancellation with automatic restocking.
