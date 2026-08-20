# CommerceForge Architecture

## 1. Architectural Style: Modular Monolith

CommerceForge is built as a **modular monolith**. Microservices are deliberately avoided to maintain simplicity, strong transactional integrity, and low operational overhead while ensuring clear domain boundaries across Django apps and React features.

```text
                         ┌───────────────────────────┐
                         │   React Client (Vite+TS)  │
                         │                           │
                         │ Customer Storefront       │
                         │ Admin Operations Console  │
                         └─────────────┬─────────────┘
                                       │
                                HTTPS / REST API (/api/v1/)
                                       │
                         ┌─────────────▼─────────────┐
                         │           Nginx           │
                         └─────────────┬─────────────┘
                                       │
       ┌───────────────────────────────▼───────────────────────────────┐
       │                 Django + Django REST Framework                │
       │                                                               │
       │ ┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐ │
       │ │   Accounts    │ │ Authorization │ │    Store (Config)     │ │
       │ └───────────────┘ └───────────────┘ └───────────────────────┘ │
       │ ┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐ │
       │ │    Catalog    │ │   Inventory   │ │    Cart & Checkout    │ │
       │ └───────────────┘ └───────────────┘ └───────────────────────┘ │
       │ ┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐ │
       │ │    Orders     │ │   Payments    │ │       Delivery        │ │
       │ └───────────────┘ └───────────────┘ └───────────────────────┘ │
       │ ┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐ │
       │ │    Refunds    │ │ Notifications │ │       WhatsApp        │ │
       │ └───────────────┘ └───────────────┘ └───────────────────────┘ │
       │ ┌───────────────┐ ┌───────────────┐ ┌───────────────────────┐ │
       │ │Recommendations│ │    Chatbot    │ │       Analytics       │ │
       │ └───────────────┘ └───────────────┘ └───────────────────────┘ │
       └────────────────┬─────────────────────────────┬────────────────┘
                        │                             │
               ┌────────▼────────┐           ┌────────▼────────┐
               │   PostgreSQL    │           │  Redis / Celery │
               └─────────────────┘           └────────┬────────┘
                                                      │
                                      ┌───────────────┼───────────────┐
                                      │               │               │
                                   Paystack        Stripe        WhatsApp
```

---

## 2. Backend Design Patterns & Layer Responsibilities

Each Django app under `backend/apps/<domain>/` strictly maintains the following structure:

```text
apps/<domain>/
├── models.py        # Database entities & model-level constraints only
├── services.py      # Business logic & write workflows (state changes, transactions)
├── selectors.py     # Read queries, data retrieval & aggregations
├── serializers.py   # Validation and JSON serialization only
├── views.py         # HTTP routing, parameter extraction & status responses (thin views)
├── permissions.py   # Authorization checks & role permission rules
├── tasks.py         # Celery background tasks
├── constants.py     # Enums, statuses, choices, and static values
├── exceptions.py    # Domain-specific exceptions
└── tests/           # Unit, service, and API tests
```

### Key Separation Rules:
1. **Never put business logic in views or serializers.**
2. **All state modifications and business transactions flow through `services.py`.**
3. **All complex read queries flow through `selectors.py`.**
4. **Row-level database locks (`select_for_update`) must be used for stock allocation and inventory workflows inside `transaction.atomic()`.**

---

## 3. Generic Product Catalog & Variant Design

To guarantee reusability across any retail industry (apparel, electronics, groceries, beauty), product attributes are decoupled:

```text
[Product]
   ├── [ProductImage]
   └── [ProductVariant]
            ├── [VariantAttributeValue] ──> [ProductAttributeValue] ──> [ProductAttribute]
            └── [Inventory]
```

- **Clothing Example:** Attribute `Size` (Values: `S`, `M`, `L`, `XL`), Attribute `Color` (Values: `Red`, `Navy`).
- **Electronics Example:** Attribute `Storage` (Values: `128GB`, `256GB`), Attribute `RAM` (Values: `8GB`, `16GB`).

---

## 4. Payment Abstraction Layer

Payment logic is isolated behind a standardized `PaymentProvider` interface:

```python
class PaymentProvider(ABC):
    @abstractmethod
    def initialize_payment(self, order: Order, **kwargs) -> PaymentInitResult: ...
    
    @abstractmethod
    def verify_payment(self, reference: str) -> PaymentVerificationResult: ...
    
    @abstractmethod
    def process_webhook(self, payload: dict, signature: str) -> WebhookProcessResult: ...
    
    @abstractmethod
    def process_refund(self, refund: Refund, **kwargs) -> RefundResult: ...
```

Implementations include:
- `PaystackProvider`
- `StripeProvider`
- `CashOnDeliveryProvider`

Orders never couple directly to a third-party SDK.

---

## 5. Event-Driven Asynchronous Notifications

System events trigger background tasks without blocking HTTP requests:

```text
[Business Workflow] ──> emit_event("ORDER_CREATED", payload)
                              │
                              ▼
                      [Celery Task Queue]
                              │
             ┌────────────────┼────────────────┐
             ▼                ▼                ▼
     [WhatsApp Channel] [Email Channel] [In-App Channel]
```

---

## 6. Frontend Architecture

The frontend (`frontend/src/`) uses a **feature-based structure**:

```text
frontend/src/
├── app/             # Router, global providers, root App
├── features/        # Feature domains (auth, products, cart, checkout, orders, admin)
│   └── <feature>/
│       ├── api/     # TanStack Query hooks & API calls
│       ├── components/
│       ├── types/
│       └── utils/
├── components/      # Shared reusable UI primitives & layout elements
├── services/        # Centralized HTTP Axios/fetch client
├── store/           # Zustand stores for client-only UI state
├── hooks/           # Shared React hooks
└── types/           # Global TypeScript definitions
```
