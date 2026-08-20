# Modular Recommendation System Architecture

## 1. Overview & Principles

CommerceForge implements a strategy-based, non-machine learning recommendation architecture designed for speed, explainability, deterministic scoring, and seamless extensibility.

Key Architectural Guarantees:
1. **Zero Machine Learning in V1:** Replaced with deterministic heuristics (category proximity, price banding, completed purchase co-occurrences, and interaction logs).
2. **Strategy Pattern:** All algorithms inherit from [BaseRecommendationStrategy](file:///c:/Users/HomePC/Desktop/e-commerce/backend/apps/recommendations/strategies/base.py) with an identical invocation contract.
3. **Domain Agnostic:** Works across apparel, electronics, consumables, etc., without hardcoding size/color fields.
4. **Context-Driven UI Integration:** Frontend requests recommendations by page context (`HOME_PAGE`, `PRODUCT_PAGE`, `CART_PAGE`).
5. **Decoupled Data Queries:** Strict separation between interaction logging (`ProductViewEvent`) and transaction history (`OrderItem`).

---

## 2. Recommendation Strategies

```mermaid
classDiagram
    class BaseRecommendationStrategy {
        <<Abstract>>
        +str name
        +str title
        +get_recommendations(user, product, cart_product_ids, session_id, limit) list~Product~
    }

    class SimilarProductsStrategy {
        +name: "SIMILAR_PRODUCTS"
        +title: "Similar Products"
        +get_recommendations()
    }

    class PopularProductsStrategy {
        +name: "POPULAR_PRODUCTS"
        +title: "Popular Products"
        +get_recommendations()
    }

    class RecentlyViewedStrategy {
        +name: "RECENTLY_VIEWED"
        +title: "Recently Viewed"
        +get_recommendations()
    }

    class FrequentlyBoughtTogetherStrategy {
        +name: "FREQUENTLY_BOUGHT_TOGETHER"
        +title: "Frequently Bought Together"
        +get_recommendations()
    }

    BaseRecommendationStrategy <|-- SimilarProductsStrategy
    BaseRecommendationStrategy <|-- PopularProductsStrategy
    BaseRecommendationStrategy <|-- RecentlyViewedStrategy
    BaseRecommendationStrategy <|-- FrequentlyBoughtTogetherStrategy
```

### 2.1 Similar Products Algorithm
- Target: Active products in the same category hierarchy or matching price bracket ($\pm 40\%$).
- Self-Exclusion: Excludes the source product being viewed.

### 2.2 Frequently Bought Together Algorithm
- Target: Co-occurrence analysis strictly from completed orders (`PAYMENT_CONFIRMED` to `DELIVERED`).
- Filters: Excludes incomplete, pending, or cancelled orders.

### 2.3 Recently Viewed Algorithm
- Target: User interaction history (`ProductViewEvent`) indexed by `(user, -viewed_at)` and `(session_id, -viewed_at)`.
- Deduplication: Anti-spam time-window updates timestamps for repeat views within 10 minutes.

### 2.4 Popular Products Algorithm
- Target: Aggregated sales volume from completed `OrderItem` records with fallback to recency.
