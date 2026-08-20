class RecommendationContext:
    HOME_PAGE = "HOME_PAGE"
    PRODUCT_PAGE = "PRODUCT_PAGE"
    CART_PAGE = "CART_PAGE"

    CHOICES = (
        (HOME_PAGE, "Home Page"),
        (PRODUCT_PAGE, "Product Detail Page"),
        (CART_PAGE, "Shopping Cart Page"),
    )


class RecommendationStrategyName:
    SIMILAR_PRODUCTS = "SIMILAR_PRODUCTS"
    POPULAR_PRODUCTS = "POPULAR_PRODUCTS"
    RECENTLY_VIEWED = "RECENTLY_VIEWED"
    FREQUENTLY_BOUGHT_TOGETHER = "FREQUENTLY_BOUGHT_TOGETHER"
