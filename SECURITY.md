# Security Policy & Guidelines (SECURITY.md)

## 1. Security Architecture

CommerceForge processes financial transactions, user personal data, and business-critical operations. Security principles must be enforced across all layers.

---

## 2. Authentication & Authorization

1. **Custom User Model:** The system uses a hardened custom user model.
2. **JWT Security:**
   - Access tokens are short-lived (default 60 minutes).
   - Refresh tokens are long-lived (default 7 days) and stored securely.
   - Token revocation and blacklisting must be used on logout.
3. **Backend Authorization Authority:**
   - The frontend role check is purely for UI display and convenience.
   - The backend API layer is the final and only authority on access control via DRF permission classes (`IsAuthenticated`, `CanManageProducts`, `CanProcessRefunds`, etc.).
   - Object-level permissions ensure customers cannot view or modify other users' carts, orders, addresses, or refund tickets.

---

## 3. Payments & Financial Transactions

1. **Zero Client Trust for Amounts & Success:**
   - The client never dictates product prices, tax computations, or discounts.
   - Frontend payment success redirects are never trusted to mark orders as paid.
2. **Server-Side Verification & Webhooks:**
   - Orders are marked as paid ONLY after verifying Paystack/Stripe cryptographic webhook signatures or performing direct backend-to-provider status inquiries.
3. **Idempotency Protection:**
   - All payment webhook handlers store incoming event IDs (`WebhookEventLog`) in database transactions to prevent double-crediting or duplicate status changes.

---

## 4. Inventory Concurrency Protection

- All inventory reservations during checkout use database transactions (`transaction.atomic`) and row-level locking (`select_for_update`) to prevent race conditions and overselling.

---

## 5. Secret & Key Management

- Never commit real API keys, secrets, private keys, or passwords to source control.
- All secrets are loaded via environment variables (`.env`).

---

## 6. Vulnerability Reporting

To report a security vulnerability, please send details to `security@commerceforge.local`.
