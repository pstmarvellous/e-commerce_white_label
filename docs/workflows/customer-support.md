# Customer Care & Human Handoff Workflow

## 1. Overview

CommerceForge offers an automated first-line conversational assistant that seamlessly escalates complex requests to human customer care agents through an integrated ticketing queue.

---

## 2. Customer Conversational Flow

1. **Session Initialization:**
   - Frontend starts or resumes a session via `POST /api/v1/chatbot/sessions/` with a client session token or authenticated JWT token.
2. **Self-Service Actions:**
   - Automated product discovery with live prices and variant options.
   - Authorized order status lookups (`ORD-YYYYMMDD-XXXX`).
   - Shipment tracking updates (`TRK-YYYYMMDD-XXXX`).
   - Store return, refund, and shipping policy guidance.
3. **Escalation Trigger:**
   - When the user asks to speak with an agent or the chatbot cannot fulfill a complex request, `create_support_ticket` is triggered.
   - The session status transitions to `HANDED_OFF_TO_HUMAN`.
   - A `SupportTicket` is generated with format `TKT-YYYYMMDD-XXXX`.

---

## 3. Human Agent Queue Management

Customer care agents manage tickets through dedicated administrative endpoints:

- **List Tickets:** `GET /api/v1/chatbot/admin/tickets/?status=OPEN&priority=HIGH`
- **View Ticket & Conversation Context:** `GET /api/v1/chatbot/admin/tickets/<ticket_id>/`
- **Update Status / Assignment / Resolution:** `PATCH /api/v1/chatbot/admin/tickets/<ticket_id>/`

### Ticket Status Lifecycle:
- `OPEN`: Newly created ticket in queue awaiting review.
- `IN_PROGRESS`: Assigned to support staff and being investigated.
- `RESOLVED`: Resolution provided to customer; sets `resolved_at`.
- `CLOSED`: Ticket concluded.
