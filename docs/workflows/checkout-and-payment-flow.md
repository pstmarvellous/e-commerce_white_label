# Checkout, Inventory & Payment Workflows

## 1. Checkout & Inventory Reservation Flow

```text
[Customer]
    │
    ├─► 1. Submit Checkout Request (POST /api/v1/checkout/)
    │
[Django API Service]
    │
    ├─► 2. Begin Transaction (transaction.atomic())
    ├─► 3. Lock Variant Inventory (select_for_update())
    ├─► 4. Check available_quantity >= requested_quantity
    │        ├─► If INSUFFICIENT: Abort & return OUT_OF_STOCK (409)
    │        └─► If SUFFICIENT:
    │                - Increment reserved_quantity
    │                - Create Order (Status: PENDING)
    │                - Snapshot OrderItems with current prices
    ├─► 5. Initialize Payment Provider (Paystack / Stripe / COD)
    ├─► 6. Commit Transaction & Return Payment Reference/Intent
    │
[Customer / Gateway]
    │
    ├─► 7. Customer completes payment on gateway
    │
[Payment Gateway Webhook]
    │
    ├─► 8. Webhook sent to backend (POST /api/v1/payments/webhook/)
    │
[Backend Webhook Processor]
    │
    ├─► 9. Verify cryptographic HMAC signature
    ├─► 10. Check Idempotency (Has event ID been processed?)
    ├─► 11. Atomic update:
    │         - Mark Payment status = SUCCESS
    │         - Mark Order status = PAYMENT_CONFIRMED
    │         - Deduct actual inventory quantity (quantity -= reserved_quantity, reserved_quantity = 0)
    ├─► 12. Emit Event ("PAYMENT_CONFIRMED", order_id)
    │         └─► Celery async worker triggers WhatsApp & Email confirmations
```
