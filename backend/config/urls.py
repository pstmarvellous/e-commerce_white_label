from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Base API V1 URLs
    path(
        "api/v1/",
        include(
            [
                path("health/", include("apps.common.urls")),
                path("auth/", include("apps.accounts.urls")),
                path("auth/", include("apps.authorization.urls")),
                path("accounts/", include("apps.accounts.urls")),
                path("store/", include("apps.store.urls")),
                path("catalog/", include("apps.catalog.urls")),
                path("inventory/", include("apps.inventory.urls")),
                path("cart/", include("apps.cart.urls")),
                path("orders/", include("apps.orders.urls")),
                path("payments/", include("apps.payments.urls")),
                path("delivery/", include("apps.delivery.urls")),
                path("deliveries/", include("apps.delivery.urls")),
                path("refunds/", include("apps.refunds.urls")),
                path("notifications/", include("apps.notifications.urls")),
                path("recommendations/", include("apps.recommendations.urls")),
                path("chatbot/", include("apps.chatbot.urls")),
            ]
        ),
    ),
    # Schema & Swagger Documentation
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
