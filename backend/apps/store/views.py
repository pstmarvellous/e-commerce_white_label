from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import IsStoreAdmin, IsSuperAdmin

from .selectors import get_active_store, get_public_store_configuration
from .serializers import StoreAdminSerializer, StoreAdminUpdateSerializer
from .services import (
    update_store_branding,
    update_store_details,
    update_store_settings,
)


class PublicStoreConfigView(APIView):
    """Retrieve public white-label store configuration, branding, and feature flags."""

    permission_classes = [AllowAny]

    def get(self, request):
        data = get_public_store_configuration()
        return Response(
            {
                "success": True,
                "data": data,
                "message": "Store configuration retrieved successfully.",
            },
            status=status.HTTP_200_OK,
        )


class AdminStoreConfigView(APIView):
    """Retrieve or update comprehensive store configuration and feature flags."""

    permission_classes = [IsStoreAdmin | IsSuperAdmin]

    def get(self, request):
        store = get_active_store()
        serializer = StoreAdminSerializer(store)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "message": "Full store configuration retrieved.",
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        store = get_active_store()
        serializer = StoreAdminUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        update_store_details(store=store, **data)
        update_store_branding(store=store, **data)
        update_store_settings(store=store, **data)

        # Refresh and return full configuration
        store.refresh_from_db()
        return Response(
            {
                "success": True,
                "data": StoreAdminSerializer(store).data,
                "message": "Store configuration updated successfully.",
            },
            status=status.HTTP_200_OK,
        )
