# Inventory Management & Concurrency Workflow

## 1. Overview

CommerceForge implements a high-throughput, concurrency-safe inventory domain designed to guarantee zero overselling even during flash sales or simultaneous checkouts.

### Core Invariants
1. **Available Stock Formula:**
   $$\text{Available Quantity} = \max(0, \text{Physical Quantity} - \text{Reserved Quantity})$$
2. **Pessimistic Concurrency Control:**
   All inventory allocations, holds, and state mutations use database row-level locking (`SELECT ... FOR UPDATE`) inside atomic transactions (`transaction.atomic()`).
3. **Deadlock Elimination in Multi-Item Orders:**
   When reserving stock for multiple line items in a cart, variant inventory rows are locked in a deterministic, sorted order (by UUID).
4. **Immutable Audit Trails:**
   Every stock adjustment, increase, decrease, checkout hold, release, and order confirmation is permanently logged in `InventoryAuditLog`.

---

## 2. Inventory Lifecycle & Reservation State Machine

```mermaid
stateDiagram-v2
    [*] --> Available: Stock Inflow / Initial Setup
    Available --> RESERVED: Checkout Initiated (reserve_stock)
    RESERVED --> CONFIRMED: Payment Successful (confirm_reservation)
    RESERVED --> RELEASED: Cart Abandoned / Timeout / Cancelled (release_reservation)
    CONFIRMED --> Available: Refund / Return Restocked (increase_stock)
    CONFIRMED --> [*]
    RELEASED --> [*]
```

### 2.1 State Transitions

| Phase | Service Function | Physical Quantity | Reserved Quantity | Available Quantity | Reservation Record Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Stock Inflow** | `increase_stock(qty=10)` | `10` | `0` | `10` | N/A |
| **2. Customer Checkout** | `reserve_stock(qty=3)` | `10` | `3` | `7` | `RESERVED` |
| **3a. Payment Confirmed** | `confirm_reservation()` | `7` (`10 - 3`) | `0` (`3 - 3`) | `7` | `CONFIRMED` |
| **3b. Checkout Cancelled** | `release_reservation()` | `10` | `0` (`3 - 3`) | `10` | `RELEASED` |

---

## 3. Concurrency Protection & Locking Strategy

### 3.1 Race Condition Prevention
When two checkout requests ($R_1$ and $R_2$) simultaneously attempt to buy the last available item:

```text
Request 1 (Tx 1)                                   Request 2 (Tx 2)
─────────────────                                  ─────────────────
BEGIN TRANSACTION                                  BEGIN TRANSACTION
SELECT FOR UPDATE (id=XYZ)  <── Row Locked         SELECT FOR UPDATE (id=XYZ)
available = 1 - 0 = 1                                 │
reserved += 1  (reserved=1)                           │ (Blocked waiting for Tx 1 lock)
COMMIT / RELEASE LOCK       ───────────────────────►  │
                                                   Acquires Lock
                                                   available = 1 - 1 = 0
                                                   RAISE InsufficientStockError (400)
                                                   ROLLBACK
```

### 3.2 Deadlock-Free Multi-Item Reservations
When order A contains Items $[X, Y]$ and order B contains Items $[Y, X]$:
If locked in arbitrary order, $Tx_A$ locks $X$ and waits for $Y$, while $Tx_B$ locks $Y$ and waits for $X$, producing a database deadlock.

**Solution:** `bulk_reserve_stock` sorts all target inventory IDs lexicographically before acquiring locks:
```python
resolved_pairs.sort(key=lambda x: str(x[0]))  # Deterministic UUID sorting
for _inv_id, var_or_inv, qty in resolved_pairs:
    inventory = _get_inventory_instance_locked(var_or_inv)
```

---

## 4. Admin API Reference

All inventory administrative operations live under `/api/v1/inventory/admin/` and require the `INVENTORY_VIEW` / `INVENTORY_UPDATE` permissions (`InventoryManager`, `StoreAdmin`, or `SuperAdmin` role).

- `GET /api/v1/inventory/admin/` - Paginated variant inventory list (with `search` and `is_low_stock` filters).
- `GET /api/v1/inventory/admin/low-stock/` - Fast query of all items requiring restocking.
- `GET /api/v1/inventory/admin/{variant_id}/` - Detailed variant inventory status.
- `POST /api/v1/inventory/admin/{variant_id}/adjust/` - Set exact physical quantity and threshold.
- `POST /api/v1/inventory/admin/{variant_id}/increase/` - Add incoming stock.
- `POST /api/v1/inventory/admin/{variant_id}/decrease/` - Write off damaged or lost stock.
- `GET /api/v1/inventory/admin/{variant_id}/logs/` - Paginated audit log of every past mutation.
