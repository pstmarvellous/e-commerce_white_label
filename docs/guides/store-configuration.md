# Guide: White-Label Store Configuration & Tenant Theming

## 1. Overview

CommerceForge is architected as a configurable white-label e-commerce platform. Without touching codebase logic, store administrators can customize branding, visual tokens, financial currencies, and feature flags via the Store Administration API or Django Admin.

---

## 2. Configuration Examples

### Example A: Fashion & Apparel Store ("Apex Threads")
- **Name:** Apex Threads
- **Currency:** USD (`$`)
- **Primary Color:** `#0F172A` (Midnight Slate)
- **Accent Color:** `#E11D48` (Rose)
- **Font Family:** `Outfit, sans-serif`
- **Feature Flags:**
  - `stripe_enabled: true`
  - `paystack_enabled: false`
  - `refund_enabled: true` (Critical for sizing exchanges)
  - `recommendations_enabled: true` (Frequently bought together / outfits)

### Example B: Electronics Store ("Voltix Tech")
- **Name:** Voltix Tech
- **Currency:** EUR (`€`)
- **Primary Color:** `#0A0A0A` (Deep Tech Black)
- **Accent Color:** `#06B6D4` (Cyan Electric)
- **Font Family:** `Inter, sans-serif`
- **Feature Flags:**
  - `stripe_enabled: true`
  - `cash_on_delivery_enabled: false`
  - `delivery_tracking_enabled: true` (Real-time serial & carrier tracking)
  - `chatbot_enabled: true` (Technical pre-purchase QA)

---

## 3. Public vs Sensitive Configuration Boundary

| Configuration Field | Exposure Level | Description |
| :--- | :--- | :--- |
| `store.name`, `currency`, `support_*` | **PUBLIC** | Required for UI rendering, headers, contact forms, currency symbols. |
| `branding.primary_color`, `font_family` | **PUBLIC** | Dynamically injected as CSS root variables on application load. |
| `features.*` flags | **PUBLIC** | Used by frontend to toggle visibility of payment methods and chat widgets. |
| `settings.tax_percentage`, `free_shipping`| **PUBLIC/PROTECTED** | Publicly shown in cart summaries; managed via admin API. |
| API Keys, Secret Keys, Webhook Secrets | **NEVER EXPOSED** | Kept in server-side environment variables (`.env`). |
