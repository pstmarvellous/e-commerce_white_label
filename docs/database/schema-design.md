# Database Schema & Entity Design

## 1. Entity Relationship Overview

```text
User (Custom)
  ├── CustomerProfile
  ├── Address (Multiple: Shipping / Billing)
  ├── Role & Permissions
  └── RefreshToken

StoreSettings (Singleton / Config)
  ├── Branding
  └── GatewaySettings

Category (Hierarchical)
  └── Product
        ├── ProductAttribute (e.g. Size, Color, Storage)
        │     └── ProductAttributeValue (e.g. S, M, L / 128GB, 256GB)
        ├── ProductVariant
        │     ├── VariantAttributeValue (M2M Link)
        │     ├── ProductImage
        │     └── Inventory (quantity, reserved_quantity)
        └── ProductImage (Gallery)

Cart (Guest Session / User)
  └── CartItem (Variant FK, Quantity, Unit Price snapshot)

Order
  ├── OrderItem (Immutable snapshots: Name, SKU, Unit Price, Variant Attributes)
  ├── Payment (Transaction Ref, Provider, Amount, Status, Webhook Payload)
  ├── Shipment (Carrier, Tracking Number, Status)
  │     └── DeliveryEvent (Timestamped status changes)
  └── Refund (Reason, Amount, Status, Admin Notes, Provider Refund ID)

Notification (Channel, Status, Recipient, Payload)
Conversation
  └── ChatMessage (Sender, Intent, Tool Calls, Content)
```

---

## 2. Invariant Rules

1. **Order Item Immutability:** Never query live `Product` or `ProductVariant` prices to compute past order totals.
2. **Inventory Availability Formula:** `available_quantity = quantity - reserved_quantity`.
3. **Pessimistic Locking:** All reservation queries must run `select_for_update()` inside `transaction.atomic()`.
