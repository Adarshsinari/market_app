from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response

from orders.serializers import AdminOrderSummarySerializer
from orders.services import OrderService
from store_admins.views import StoreAdminAPIView

from .admin_services import CustomerAdminService
from .serializers import AddressSerializer

RECENT_ORDERS = 10


class CustomerPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 50


def customer_data(customer, totals):
    return {
        "id": customer.id,
        "name": customer.name,
        "email": customer.email,
        "phone_number": customer.phone_number,
        "status": customer.status,
        "created_at": customer.created_at,
        "last_login_at": customer.last_login_at,
        "orders": totals.get("orders", 0),
        "spent": str(totals.get("spent") or 0),
    }


class AdminCustomerListView(StoreAdminAPIView):
    """GET /api/admin/customers/?q=&status=&limit=&offset="""

    def get(self, request):
        customers = CustomerAdminService.queryset(
            request.client,
            q=request.query_params.get("q"),
            status=request.query_params.get("status") or None,
        )

        paginator = CustomerPagination()
        page = paginator.paginate_queryset(customers, request, view=self)
        totals = CustomerAdminService.order_totals(request.client, [c.id for c in page])

        return Response(
            {
                "data": [customer_data(c, totals.get(c.id, {})) for c in page],
                "count": paginator.count,
            }
        )


class AdminCustomerDetailView(StoreAdminAPIView):
    """GET /api/admin/customers/<id>/"""

    def get(self, request, customer_id):
        customer = CustomerAdminService.get(request.client, customer_id)
        totals = CustomerAdminService.order_totals(request.client, [customer.id])
        orders = OrderService.list(request.client, user=customer)[:RECENT_ORDERS]

        return Response(
            {
                "data": {
                    **customer_data(customer, totals.get(customer.id, {})),
                    "addresses": AddressSerializer(CustomerAdminService.addresses(customer), many=True).data,
                    "recent_orders": AdminOrderSummarySerializer(orders, many=True).data,
                }
            }
        )
