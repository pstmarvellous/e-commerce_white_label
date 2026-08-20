from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageInventory
from apps.common.pagination import StandardResultsSetPagination

from .selectors import (
    get_inventory_for_variant,
    list_inventories,
    list_inventory_audit_logs,
    list_low_stock_inventories,
)
from .serializers import (
    InventoryAuditLogSerializer,
    InventorySerializer,
    StockAdjustmentSerializer,
    StockIncreaseDecreaseSerializer,
)
from .services import (
    adjust_stock,
    decrease_stock,
    increase_stock,
)


class AdminInventoryListView(APIView):
    """List inventory status for all product variants with search and low-stock filtering."""

    permission_classes = (CanManageInventory,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        search = request.query_params.get("search")
        low_stock_param = request.query_params.get("is_low_stock")
        is_low_stock = None
        if low_stock_param is not None:
            is_low_stock = low_stock_param.lower() in ["true", "1"]

        inventories = list_inventories(is_low_stock=is_low_stock, search=search)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(inventories, request)
        serializer = InventorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminLowStockListView(APIView):
    """Retrieve all variants currently at or below their low-stock threshold."""

    permission_classes = (CanManageInventory,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        inventories = list_low_stock_inventories()
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(inventories, request)
        serializer = InventorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminInventoryDetailView(APIView):
    """Retrieve inventory details for a specific product variant."""

    permission_classes = (CanManageInventory,)

    def get(self, request: Request, variant_id: str) -> Response:
        inventory = get_inventory_for_variant(variant_id=str(variant_id))
        serializer = InventorySerializer(inventory)
        return Response({"success": True, "data": serializer.data})


class AdminInventoryAdjustStockView(APIView):
    """Manually override on-hand physical quantity or stock thresholds."""

    permission_classes = (CanManageInventory,)

    def post(self, request: Request, variant_id: str) -> Response:
        serializer = StockAdjustmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        inventory = adjust_stock(
            variant_or_inventory=str(variant_id),
            new_quantity=data["new_quantity"],
            low_stock_threshold=data.get("low_stock_threshold"),
            is_trackable=data.get("is_trackable"),
            reason=data.get("reason", "Manual adjustment"),
            reference_id=data.get("reference_id", ""),
            user=request.user,
        )
        return Response(
            {
                "success": True,
                "message": "Stock adjusted successfully.",
                "data": InventorySerializer(inventory).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminInventoryIncreaseStockView(APIView):
    """Increase physical stock for a variant (e.g. warehouse delivery)."""

    permission_classes = (CanManageInventory,)

    def post(self, request: Request, variant_id: str) -> Response:
        serializer = StockIncreaseDecreaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        inventory = increase_stock(
            variant_or_inventory=str(variant_id),
            quantity=data["quantity"],
            reason=data.get("reason", "Stock replenishment"),
            reference_id=data.get("reference_id", ""),
            user=request.user,
        )
        return Response(
            {
                "success": True,
                "message": f"Successfully increased stock by {data['quantity']}.",
                "data": InventorySerializer(inventory).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminInventoryDecreaseStockView(APIView):
    """Decrease physical stock for a variant (e.g. damaged stock / shrinkage)."""

    permission_classes = (CanManageInventory,)

    def post(self, request: Request, variant_id: str) -> Response:
        serializer = StockIncreaseDecreaseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        inventory = decrease_stock(
            variant_or_inventory=str(variant_id),
            quantity=data["quantity"],
            reason=data.get("reason", "Stock reduction"),
            reference_id=data.get("reference_id", ""),
            user=request.user,
        )
        return Response(
            {
                "success": True,
                "message": f"Successfully decreased stock by {data['quantity']}.",
                "data": InventorySerializer(inventory).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminInventoryAuditLogListView(APIView):
    """Retrieve the audit log history for a variant's inventory."""

    permission_classes = (CanManageInventory,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request, variant_id: str) -> Response:
        inventory = get_inventory_for_variant(variant_id=str(variant_id))
        logs = list_inventory_audit_logs(inventory_id=str(inventory.id))

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(logs, request)
        serializer = InventoryAuditLogSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
