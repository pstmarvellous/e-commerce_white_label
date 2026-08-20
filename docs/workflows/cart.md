# Shopping Cart & Checkout Session Workflow

## 1. Overview

CommerceForge implements a versatile shopping cart module in `apps.cart` supporting:
- Persistent guest carts identified via client session tokens (`guest_token` / `X-Guest-Cart-Token` header).
- Authenticated customer carts linked to user accounts.
- Seamless, predictable cart merging upon guest authentication/login.
- **Non-authoritative cart pricing:** Cart line item prices are preview snapshots. Authoritative prices and live inventory allocations are strictly recalculated upon validation and checkout order creation.

---

## 2. Guest Cart Identification

Guest clients generate or receive a UUID `guest_token`. The frontend includes this token on all cart requests using the standard custom HTTP header:

```http
X-Guest-Cart-Token: 3fa85f64-5717-4562-b3fc-2c963f66afa6
```

Alternatively, `?guest_token=<uuid>` can be supplied as a query parameter or JSON body property.

---

## 3. Cart Merge Lifecycle

When a guest customer adds items to a guest cart and subsequently logs in or registers:

```mermaid
flowchart TD
    GuestSession[Guest Session with X-Guest-Cart-Token] -->|Browse & Add Items| GuestCart[Guest Cart: 2x Denim Jacket M, 1x Tote Bag]
    UserLogin[Customer Authenticates / Logs In] -->|Auth Token Received| MergeCall[POST /api/v1/cart/merge/]
    MergeCall --> CheckUserCart{Does Active User Cart Exist?}
    CheckUserCart -->|No| Promote[Transfer items & associate with User]
    CheckUserCart -->|Yes| MergeItems[Merge Line Items]
    MergeItems --> SumDuplicates[Duplicate items: Sum quantities\nUnique items: Transfer to User Cart]
    SumDuplicates --> DeactivateGuest[Set Guest Cart is_active = False]
    DeactivateGuest --> ReturnMerged[Return Live User Cart Summary]
```

### Duplicate Item Resolution Rule
If the same product/variant combination exists in both the guest cart and the authenticated user's cart:
$$\text{Merged Quantity} = \text{User Cart Quantity} + \text{Guest Cart Quantity}$$

---

## 4. Non-Authoritative Price & Inventory Validation

At any point, and especially prior to initiating the checkout payment session:

```mermaid
sequenceDiagram
    participant Frontend as Frontend / Client
    participant CartAPI as Cart Service / API
    participant Catalog as apps.catalog
    participant Inventory as apps.inventory

    Frontend->>CartAPI: GET /api/v1/cart/validate/
    CartAPI->>Catalog: Fetch active status & live effective prices
    CartAPI->>Inventory: Query live available_quantity (quantity - reserved)
    alt Any Item Inactive or Stock < Cart Quantity
        CartAPI-->>Frontend: { is_valid: false, errors: [...] }
    else All Items Available & Active
        CartAPI-->>Frontend: { is_valid: true, summary: { live subtotal, items } }
    end
```

---

## 5. API Reference

All cart endpoints are mounted under `/api/v1/cart/`:

### 5.1 Retrieve Current Cart
- **Method:** `GET`
- **Path:** `/api/v1/cart/`
- **Headers:** `X-Guest-Cart-Token: <uuid>` (for guests) OR `Authorization: Bearer <token>` (for users)
- **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "cart_id": "93b0f51c-8e43-4e4b-a253-157945d8b76c",
    "guest_token": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "is_guest": true,
    "is_active": true,
    "total_items_count": 1,
    "total_quantity": 2,
    "subtotal": "160.00",
    "currency": "USD",
    "has_unavailable_items": false,
    "has_price_changes": false,
    "items": [
      {
        "id": "239b1a51-9e7f-44a1-b844-4861c8a14912",
        "product_id": "41a54b38-2d88-4f11-9257-19e075fa0901",
        "product_name": "Denim Jacket",
        "product_slug": "denim-jacket",
        "product_sku": "DJ-01",
        "variant_id": "84aa926b-f41e-4508-8e67-d86b72d21102",
        "variant_sku": "DJ-01-M",
        "variant_name": "Medium",
        "variant_attributes": [
          {
            "attribute_name": "Size",
            "attribute_code": "size",
            "value": "M",
            "display_value": "Medium"
          }
        ],
        "quantity": 2,
        "unit_price_snapshot": "80.00",
        "live_unit_price": "80.00",
        "live_line_total": "160.00",
        "price_changed": false,
        "is_in_stock": true,
        "available_stock": 15,
        "is_active": true,
        "image_url": "http://localhost:8000/media/products/jacket.jpg",
        "created_at": "2026-08-20T21:00:00Z",
        "updated_at": "2026-08-20T21:00:00Z"
      }
    ]
  }
}
```

### 5.2 Add Item
- **Method:** `POST`
- **Path:** `/api/v1/cart/items/`
- **Body:**
```json
{
  "product_id": "41a54b38-2d88-4f11-9257-19e075fa0901",
  "variant_id": "84aa926b-f41e-4508-8e67-d86b72d21102",
  "quantity": 1
}
```

### 5.3 Update Item Quantity
- **Method:** `PATCH`
- **Path:** `/api/v1/cart/items/{item_id}/`
- **Body:** `{"quantity": 3}` (setting quantity to 0 removes the item)

### 5.4 Remove Item
- **Method:** `DELETE`
- **Path:** `/api/v1/cart/items/{item_id}/`

### 5.5 Clear Cart
- **Method:** `DELETE`
- **Path:** `/api/v1/cart/`

### 5.6 Merge Guest Cart on Login
- **Method:** `POST`
- **Path:** `/api/v1/cart/merge/`
- **Headers:** `Authorization: Bearer <user_token>`
- **Body:** `{"guest_token": "3fa85f64-5717-4562-b3fc-2c963f66afa6"}`

### 5.7 Validate Cart
- **Method:** `GET`
- **Path:** `/api/v1/cart/validate/`
- **Response (`200 OK`):**
```json
{
  "success": true,
  "data": {
    "is_valid": true,
    "errors": [],
    "summary": { ... }
  }
}
```
