# AI Customer Care Chatbot Architecture

## 1. Core Principles & Security Constraints

CommerceForge implements an audited, tool-governed conversational AI architecture in `backend/apps/chatbot`.

### Key Security Principles:
1. **Zero Direct Database Access for AI:** The AI model is strictly prohibited from running unrestricted SQL queries or accessing raw ORM models.
2. **Authorized Tool Execution Layer:** The LLM can only request approved application tools (`search_products`, `get_product_details`, `get_order_status`, `get_shipment_status`, `get_refund_policy`, `get_shipping_policy`, `create_support_ticket`).
3. **Customer Data Ownership Guardrails:** Sensitive endpoints (e.g. order details and tracking) verify that the requesting authenticated user or guest session matches the customer ownership of the target order. Cross-customer data leakage is strictly prevented.
4. **Provider-Agnostic AI Interface:** The core business services interact only with [BaseLLMProvider](file:///c:/Users/HomePC/Desktop/e-commerce/backend/apps/chatbot/providers/base.py), allowing swapping between OpenAI, Gemini, local Ollama endpoints, or rule-based mock matchers.

---

## 2. End-to-End Request Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant UI as React Chat Widget
    participant API as Chatbot API (/api/v1/chatbot/)
    participant Service as Chatbot Service (apps.chatbot.services)
    participant Provider as BaseLLMProvider (OpenAI / Gemini / Mock)
    participant Tools as Tool Executor (apps.chatbot.tools)
    participant DB as PostgreSQL Database

    Customer->>UI: "Where is my order ORD-2026-0001?"
    UI->>API: POST /sessions/{id}/messages/send/ {"content": "..."}
    API->>Service: process_user_message(session, content, user)
    Service->>DB: Save ChatMessage(role=USER)
    Service->>Provider: generate_response(messages, tools)
    Provider-->>Service: ToolCall("get_order_status", {"order_number": "ORD-2026-0001"})
    
    Service->>DB: Save ChatMessage(role=ASSISTANT, tool_calls=[...])
    Service->>Tools: execute_tool("get_order_status", args, user, session)
    Tools->>DB: Query Order & Verify Customer Ownership
    Tools-->>Service: Tool Result (order status, line items)
    Service->>DB: Save ChatMessage(role=TOOL, content=result)
    
    Service->>Provider: generate_response(updated_messages, tools)
    Provider-->>Service: Final synthesized assistant response
    Service->>DB: Save ChatMessage(role=ASSISTANT, content=reply)
    Service-->>API: Return assistant ChatMessage
    API-->>UI: 200 OK {"reply": {...}}
    UI-->>Customer: Display conversational reply
```

---

## 3. Tool Registry & Schema Enforcement

All allowed tools adhere to the standard JSON function-calling schema:

| Tool Name | Purpose | Ownership Verification |
|---|---|---|
| `search_products` | Search catalog by query, category, price | Public / Filter active catalog |
| `get_product_details` | Detailed product information, stock, variants | Public / Filter active catalog |
| `get_order_status` | Detailed order timeline and items | **Strict Ownership** (`order.user == user` or email match) |
| `get_shipment_status` | Tracking milestones and delivery updates | Safe lookup / Sanitized checkpoints |
| `get_refund_policy` | Store return rules and time window | Public store configuration |
| `get_shipping_policy` | Shipping options, rates, timeframes | Public store configuration |
| `create_support_ticket` | Escalate conversation to human support queue | Creates `SupportTicket`, flags session |

---

## 4. Human Handoff Lifecycle

```mermaid
stateDiagram-v2
    [*] --> ACTIVE: Chat Session Started
    ACTIVE --> ACTIVE: Automated Conversational Turns & Tool Calls
    ACTIVE --> HANDED_OFF_TO_HUMAN: Escalate or create_support_ticket()
    HANDED_OFF_TO_HUMAN --> CLOSED: Support Ticket Resolved by Staff
    CLOSED --> ACTIVE: New Customer Message
```
