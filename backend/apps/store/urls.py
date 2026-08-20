from django.urls import path

from .views import AdminStoreConfigView, PublicStoreConfigView

urlpatterns = [
    path("config/", PublicStoreConfigView.as_view(), name="store-public-config"),
    path("admin/config/", AdminStoreConfigView.as_view(), name="store-admin-config"),
]
