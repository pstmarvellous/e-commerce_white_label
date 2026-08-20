# Recommendations & View Tracking Workflow

## 1. Page Context Flow

Frontend views invoke the recommendations hub by specifying display context:

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant Frontend as Web Client (Next.js / Vite)
    participant RecAPI as GET /api/v1/recommendations/
    participant RecService as apps.recommendations.services
    participant Factory as Strategy Factory
    participant DB as PostgreSQL

    Customer->>Frontend: Open Product Page (Product ID: 123)
    Frontend->>RecAPI: POST /views/track/ (product_id: 123, session_id: "xyz")
    RecAPI->>DB: Log / Refresh ProductViewEvent
    
    Frontend->>RecAPI: GET /?context=PRODUCT_PAGE&product_id=123
    RecAPI->>RecService: get_recommendations_for_context(PRODUCT_PAGE, product_id=123)
    RecService->>Factory: get_strategies_for_context("PRODUCT_PAGE")
    Factory-->>RecService: [FrequentlyBoughtTogether, SimilarProducts, PopularProducts]
    
    loop For each strategy
        RecService->>DB: Execute strategy query
    end
    
    RecService-->>RecAPI: Return grouped sections
    RecAPI-->>Frontend: 200 OK (sections with serialized products)
    Frontend-->>Customer: Render Carousels ("Frequently Bought Together", "Similar Products")
```

---

## 2. Recommendation Contexts

| Context | Configured Strategy Sections |
|---|---|
| `HOME_PAGE` | Recently Viewed, Popular Products |
| `PRODUCT_PAGE` | Frequently Bought Together, Similar Products, Popular Products |
| `CART_PAGE` | Frequently Bought Together, Popular Products |

---

## 3. REST API Reference

### 3.1 Tracking Product Views
- **Endpoint:** `POST /api/v1/recommendations/views/track/`
- **Request Body:**
  ```json
  {
    "product_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "session_id": "guest_session_token_xyz"
  }
  ```

### 3.2 Context Recommendations Hub
- **Endpoint:** `GET /api/v1/recommendations/?context=HOME_PAGE`
- **Query Params:**
  - `context`: `HOME_PAGE`, `PRODUCT_PAGE`, `CART_PAGE`
  - `product_id`: UUID (required for `PRODUCT_PAGE`)
  - `session_id`: String (optional guest tracker)
  - `limit`: Integer (default 10)

### 3.3 Direct Strategy Endpoints
- `GET /api/v1/recommendations/similar/<product_id>/`
- `GET /api/v1/recommendations/popular/`
- `GET /api/v1/recommendations/recently-viewed/?session_id=<id>`
