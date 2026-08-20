# Third-Party Integrations: Payment Providers

## 1. Paystack Integration
- **Auth:** Bearer secret key in headers.
- **Webhook:** HMAC SHA512 signature in `x-paystack-signature` header compared against `PAYSTACK_WEBHOOK_SECRET`.
- **Flow:** Initialize via `/transaction/initialize`, listen for `charge.success` webhook event.

## 2. Stripe Integration
- **Auth:** Bearer secret key in headers.
- **Webhook:** `stripe.Webhook.construct_event` with `stripe-signature` header and `STRIPE_WEBHOOK_SECRET`.
- **Flow:** Create `PaymentIntent`, confirm on `payment_intent.succeeded` webhook event.

## 3. Cash on Delivery (COD)
- **Flow:** No external gateway call. Order created with `payment_status = PENDING`.
- **Settlement:** Marked as `PAID` by administrator upon verified delivery confirmation.
