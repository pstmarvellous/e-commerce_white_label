# Admin Backoffice Operations Guide

## 1. Overview

The CommerceForge Admin Console (`/admin`) equips store managers and customer care staff to run e-commerce operations.

---

## 2. Standard Operational Workflows

### 2.1 Catalog & Product Management
1. Navigate to **Catalog > Attributes** to define custom specification dimensions (e.g. `Memory`, `Color`, `Size`).
2. Navigate to **Catalog > Categories** to organize the category hierarchy.
3. In **Catalog > Products**, click **Add Product** to create the master product and add variants with custom SKUs and attribute values.

### 2.2 Order Processing & Fulfillment
1. In **Sales > Orders**, filter by status `PAYMENT_CONFIRMED`.
2. Inspect order details and click **Begin Processing** when packing.
3. In **Sales > Deliveries**, assign carrier tracking numbers and click **Mark as Shipped**.
4. Log carrier checkpoint milestones as the parcel moves through distribution hubs.

### 2.3 Refund Review & Gateway Disbursement
1. In **Sales > Refunds**, review incoming return claims.
2. Mark claim as **Under Review** during physical parcel return inspection.
3. Click **Approve & Disburse** to trigger the backend server-to-server gateway refund API.

### 2.4 Customer Care & Support Tickets
1. In **Customers > Support Tickets**, view human escalation tickets from the AI chatbot.
2. Assign agent and update priority.
3. Provide resolution notes and transition ticket to `RESOLVED`.

### 2.5 White-Label Store Branding & Feature Toggles
1. In **Store Operations > Store Settings**, adjust store name, support contacts, brand color `#hex`, and typography.
2. Toggle feature flags (`stripe_enabled`, `paystack_enabled`, `cash_on_delivery_enabled`, `refund_enabled`, `chatbot_enabled`).
