from django.db.models import Count, Q, Sum
from rest_framework.exceptions import NotFound

from orders.models import Order

from .models import Address, User


class CustomerAdminService:
    """The store admin's read-only view of their own customers."""

    @classmethod
    def queryset(cls, client, q=None, status=None):
        customers = User.objects.filter(client=client).order_by("-id")

        if status:
            customers = customers.filter(status=status)

        if q:
            q = q.strip()
            customers = customers.filter(
                Q(email__icontains=q) | Q(name__icontains=q) | Q(phone_number__icontains=q)
            )

        return customers

    @classmethod
    def get(cls, client, customer_id):
        customer = User.objects.filter(client=client, id=customer_id).first()

        if not customer:
            raise NotFound("Customer not found.")

        return customer

    @classmethod
    def order_totals(cls, client, customer_ids):
        """Order count and money spent per customer, in one grouped query. Cancelled orders are not spend."""
        rows = (
            Order.objects.filter(client=client, user_id__in=customer_ids)
            .values("user_id")
            .annotate(
                orders=Count("id"),
                spent=Sum("total", filter=~Q(status=Order.Status.CANCELLED)),
            )
        )

        return {row["user_id"]: row for row in rows}

    @classmethod
    def addresses(cls, customer):
        return Address.objects.filter(user=customer).order_by("-is_default", "-id")
