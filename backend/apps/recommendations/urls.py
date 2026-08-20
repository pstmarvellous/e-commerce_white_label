from django.urls import path

from .views import (
    ContextRecommendationsAPIView,
    PopularProductsAPIView,
    RecentlyViewedAPIView,
    SimilarProductsAPIView,
    TrackProductViewAPIView,
)

urlpatterns = [
    # Page Context Recommendations Hub
    path("", ContextRecommendationsAPIView.as_view(), name="context-recommendations"),

    # Interaction Logging
    path("views/track/", TrackProductViewAPIView.as_view(), name="track-product-view"),

    # Direct Single-Strategy Endpoints
    path("similar/<uuid:product_id>/", SimilarProductsAPIView.as_view(), name="similar-products"),
    path("popular/", PopularProductsAPIView.as_view(), name="popular-products"),
    path("recently-viewed/", RecentlyViewedAPIView.as_view(), name="recently-viewed"),
]
