from django.db.models import Count, Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Product, ProductVariant
from clients.models import Client
from orders.models import Order
from users.models import User

from .authentication import StoreAdminJWTAuthentication
from .models import StoreAdmin
from .permissions import IsStoreAdmin

LOW_STOCK = 5
RECENT = 5


class DashboardService:
    """A handful of plain counts. Nothing here scans more than one table per query."""

    @classmethod
    def for_admin(cls, client):
        by_status = {
            row["status"]: row
            for row in Order.objects.filter(client=client)
            .values("status")
            .annotate(count=Count("id"), total=Sum("total"))
        }
        counts = {s.value: by_status.get(s.value, {}).get("count", 0) for s in Order.Status}
        # Cancelled orders are not sales.
        sales = sum(
            row["total"] or 0 for status, row in by_status.items() if status != Order.Status.CANCELLED
        )

        recent = Order.objects.filter(client=client).order_by("-number")[:RECENT]

        return {
            "products": Product.objects.filter(client=client, status=Product.Status.ACTIVE).count(),
            "customers": User.objects.filter(client=client, status=User.Status.ACTIVE).count(),
            "low_stock": ProductVariant.objects.filter(
                client=client,
                status=ProductVariant.Status.ACTIVE,
                product__status=Product.Status.ACTIVE,
                stock_quantity__lte=LOW_STOCK,
            ).count(),
            "low_stock_limit": LOW_STOCK,
            "orders": counts,
            "orders_total": sum(counts.values()),
            "sales": str(sales),
            "recent_orders": [
                {
                    "number": order.number,
                    "name": order.shipping_name,
                    "total": str(order.total),
                    "status": order.status,
                    "created_at": order.created_at,
                }
                for order in recent
            ],
        }

    @classmethod
    def for_super_user(cls):
        by_status = {
            row["status"]: row["count"]
            for row in Client.objects.values("status").annotate(count=Count("id"))
        }
        recent = Client.objects.order_by("-id")[:RECENT]

        return {
            "clients": {
                "active": by_status.get(Client.Status.ACTIVE, 0),
                "inactive": by_status.get(Client.Status.INACTIVE, 0),
            },
            "products": Product.objects.count(),
            "orders": Order.objects.count(),
            "customers": User.objects.count(),
            "recent_clients": [
                {
                    "id": client.id,
                    "name": client.name,
                    "domain": client.domain,
                    "status": client.status,
                    "created_at": client.created_at,
                }
                for client in recent
            ],
        }


class DashboardView(APIView):
    """GET /api/admin/dashboard/ — the numbers for the signed-in role."""

    authentication_classes = [StoreAdminJWTAuthentication]
    permission_classes = [IsStoreAdmin]

    def get(self, request):
        if request.user.role == StoreAdmin.Role.SUPER_USER:
            data = DashboardService.for_super_user()
        else:
            data = DashboardService.for_admin(request.client)

        return Response({"data": {"role": request.user.role, **data}})
