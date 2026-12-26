from rest_framework import status
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from store_admins.views import StoreAdminAPIView
from user_authentication.views import PublicAPIView

from .cart import CartService
from .serializers import (
    AdminOrderSerializer,
    AdminOrderSummarySerializer,
    CartSerializer,
    OrderFilterSerializer,
    OrderSerializer,
    OrderStatusSerializer,
    OrderSummarySerializer,
    PlaceOrderSerializer,
)
from .services import OrderService

SHIPPING_FIELDS = [
    "shipping_name",
    "shipping_phone",
    "shipping_address_line1",
    "shipping_address_line2",
    "shipping_city",
    "shipping_state",
    "shipping_pincode",
]


class OrderPagination(LimitOffsetPagination):
    default_limit = 10
    max_limit = 50


def order_list(request, view, orders, serializer_class):
    """One page of orders, in the same shape as the product lists."""

    paginator = OrderPagination()
    page = paginator.paginate_queryset(orders, request, view=view)

    return Response(
        {
            "message": "Orders retrieved successfully.",
            "data": serializer_class(page, many=True).data,
            "count": paginator.count,
            "next": paginator.get_next_link(),
            "previous": paginator.get_previous_link(),
        }
    )


class CartCheckView(PublicAPIView):
    """POST /api/store/cart/check/"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "cart_check"

    def post(self, request):
        serializer = CartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response(
            {
                "message": "Cart checked successfully.",
                "data": CartService.check(request.client, serializer.validated_data["items"]),
            }
        )


class CustomerOrderView(APIView):
    """Base for the signed-in customer's order endpoints."""

    permission_classes = [IsAuthenticated]


class CustomerOrderListView(CustomerOrderView):
    """GET and POST /api/store/orders/"""

    throttle_scope = "order_place"

    def get_throttles(self):
        # Only placing an order is limited; reading the history is not.
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get(self, request):
        return order_list(
            request, self, OrderService.list(request.client, request.user), OrderSummarySerializer
        )

    def post(self, request):
        serializer = PlaceOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        order = OrderService.place(
            request.client,
            request.user,
            data["items"],
            {field: data[field] for field in SHIPPING_FIELDS if field in data},
            note=data.get("note", ""),
        )

        return Response(
            {
                "message": "Order placed successfully.",
                "data": OrderSerializer(order).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CustomerOrderDetailView(CustomerOrderView):
    """GET /api/store/orders/<number>/"""

    def get(self, request, number):
        order = OrderService.get(request.client, number, request.user)

        return Response(
            {
                "message": "Order retrieved successfully.",
                "data": OrderSerializer(order).data,
            }
        )


class CustomerOrderCancelView(CustomerOrderView):
    """POST /api/store/orders/<number>/cancel/"""

    def post(self, request, number):
        order = OrderService.cancel(request.client, number, request.user)

        return Response(
            {
                "message": "Order cancelled successfully.",
                "data": OrderSerializer(order).data,
            }
        )


class AdminOrderListView(StoreAdminAPIView):
    """GET /api/admin/orders/?status=&q="""

    def get(self, request):
        filters = OrderFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)

        return order_list(
            request,
            self,
            OrderService.list(request.client, **filters.validated_data),
            AdminOrderSummarySerializer,
        )


class AdminOrderDetailView(StoreAdminAPIView):
    """GET /api/admin/orders/<number>/"""

    def get(self, request, number):
        order = OrderService.get(request.client, number)

        return Response(
            {
                "message": "Order retrieved successfully.",
                "data": AdminOrderSerializer(order).data,
            }
        )


class AdminOrderStatusView(StoreAdminAPIView):
    """POST /api/admin/orders/<number>/status/ with {"status": "CONFIRMED" | "SHIPPED" | "DELIVERED" | "CANCELLED"}"""

    def post(self, request, number):
        serializer = OrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_status = serializer.validated_data["status"]

        if new_status == "CANCELLED":
            order = OrderService.cancel(request.client, number)
        else:
            order = OrderService.advance(request.client, number, new_status)

        return Response(
            {
                "message": "Order updated successfully.",
                "data": AdminOrderSerializer(order).data,
            }
        )


class AdminOrderPaidView(StoreAdminAPIView):
    """POST /api/admin/orders/<number>/mark-paid/"""

    def post(self, request, number):
        order = OrderService.mark_paid(request.client, number)

        return Response(
            {
                "message": "Order marked as paid.",
                "data": AdminOrderSerializer(order).data,
            }
        )
