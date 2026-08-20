# System Requirements Specification

## 1. Functional Scope

CommerceForge is a single-vendor, multi-tenant capable, white-label e-commerce platform.

### Core Modules:
1. **Accounts & RBAC:** Custom user model (Email/Phone), JWT auth, 6 distinct user roles.
2. **Store Configuration:** Dynamic branding, contact information, regional settings, and payment gateway toggles.
3. **Generic Catalog:** Hierarchical categories, generic product attributes & values, variants, image galleries.
4. **Inventory & Stock:** Reserved quantities, real-time availability calculation, optimistic/pessimistic concurrency safety.
5. **Cart & Checkout:** Anonymous guest carts, authenticated user carts, merge-on-login logic, multi-step checkout.
6. **Order Processing:** State machine transitions, immutable historical item snapshots, audit events.
7. **Payments:** Payment abstraction layer for Paystack, Stripe, and Cash on Delivery with idempotent webhooks.
8. **Delivery & Logistics:** Carrier shipment generation, tracking numbers, timeline progress milestones.
9. **Refunds & Returns:** Customer return requests, administrative review, automatic gateway refunds, and audit logging.
10. **Notifications & WhatsApp:** Background asynchronous notification dispatch via Celery.
11. **Chatbot Support:** Hybrid tool-assisted AI customer service with human escalation.
12. **Recommendations:** Rule-based similar, popular, recently viewed, and frequently bought together strategies.

---

## 2. Non-Functional Requirements

- **Performance:** Sub-200ms API response time for catalog browsing and cart operations.
- **Data Integrity:** Strict foreign keys, transactional boundaries, snapshots of order pricing.
- **Availability & Scalability:** Stateless backend APIs, Redis caching, Celery task distribution.
- **Security:** HTTPS only in production, JWT token rotation, cryptographic webhook signatures, parameterized ORM queries.
