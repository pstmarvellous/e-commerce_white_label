from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.common.pagination import StandardResultsSetPagination
from apps.orders.selectors import get_order_by_id

from .exceptions import ShipmentNotFoundError
from .selectors import (
    get_order_shipment,
    get_shipment_by_id,
    get_shipment_by_tracking_number,
    list_admin_shipments,
)
from .serializers import (
    DeliveryEventCreateSerializer,
    DeliveryEventSerializer,
    ShipmentCreateSerializer,
    ShipmentDetailSerializer,
    ShipmentListSerializer,
    ShipmentStatusUpdateSerializer,
    ShipmentTimelineSerializer,
)
from .services import (
    add_delivery_checkpoint_event,
    create_shipment_for_order,
    update_shipment_status,
)


class CustomerTrackingView(APIView):
    """Public customer parcel tracking endpoint by tracking number."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request, tracking_number: str) -> Response:
        shipment = get_shipment_by_tracking_number(tracking_number=tracking_number)
        serializer = ShipmentTimelineSerializer(shipment)
        return Response({"success": True, "data": serializer.data})


class CustomerOrderShipmentView(APIView):
    """Retrieve shipment details for an authenticated customer's order."""

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request, order_id: str) -> Response:
        shipment = get_order_shipment(order_id=str(order_id), user=request.user)
        if not shipment:
            raise ShipmentNotFoundError("No shipment has been generated for this order yet.")
        serializer = ShipmentDetailSerializer(shipment)
        return Response({"success": True, "data": serializer.data})


class AdminShipmentCreateView(APIView):
    """Admin endpoint to generate a new shipment consignment for an order."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request) -> Response:
        serializer = ShipmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_order_by_id(order_id=str(data["order_id"]))
        shipment = create_shipment_for_order(
            order=order,
            carrier=data.get("carrier", "MANUAL"),
            estimated_delivery_date=data.get("estimated_delivery_date"),
            notes=data.get("notes", ""),
            user=request.user,
        )

        full_shipment = get_shipment_by_id(shipment_id=str(shipment.id))
        return Response(
            {
                "success": True,
                "message": f"Shipment generated with tracking number {shipment.tracking_number}.",
                "data": ShipmentDetailSerializer(full_shipment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminShipmentListView(APIView):
    """Admin endpoint to list all shipments across the store or create a new shipment."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        carrier_param = request.query_params.get("carrier")
        search_param = request.query_params.get("search")

        shipments = list_admin_shipments(
            status=status_param,
            carrier=carrier_param,
            search=search_param,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(shipments, request)
        serializer = ShipmentListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request: Request) -> Response:
        return AdminShipmentCreateView().post(request)


class AdminShipmentDetailView(APIView):
    """Admin endpoint to retrieve full shipment and event audit history."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, shipment_id: str) -> Response:
        shipment = get_shipment_by_id(shipment_id=str(shipment_id))
        serializer = ShipmentDetailSerializer(shipment)
        return Response({"success": True, "data": serializer.data})


class AdminShipmentStatusUpdateView(APIView):
    """Admin endpoint to advance shipment status and synchronize order state."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, shipment_id: str) -> Response:
        serializer = ShipmentStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        shipment = update_shipment_status(
            shipment_or_id=str(shipment_id),
            status=data["status"],
            location=data.get("location", ""),
            description=data.get("description", ""),
            user=request.user,
        )

        full_shipment = get_shipment_by_id(shipment_id=str(shipment.id))
        return Response(
            {
                "success": True,
                "message": f"Shipment status updated to {shipment.status}.",
                "data": ShipmentDetailSerializer(full_shipment).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminDeliveryEventCreateView(APIView):
    """Admin endpoint to append an intermediate location checkpoint event."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, shipment_id: str) -> Response:
        serializer = DeliveryEventCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        event = add_delivery_checkpoint_event(
            shipment_or_id=str(shipment_id),
            location=data["location"],
            description=data["description"],
            status=data.get("status"),
            user=request.user,
        )

        return Response(
            {
                "success": True,
                "message": "Delivery checkpoint logged successfully.",
                "data": DeliveryEventSerializer(event).data,
            },
            status=status.HTTP_201_CREATED,
        )
