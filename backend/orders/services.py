from decimal import Decimal

from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from catalog.models import Product, ProductVariant
from catalog.product_services import save_checked
from catalog.services import lock_store
from catalog.storefront_services import StorefrontService

from .emails import send_order_email
from .models import FIRST_ORDER_NUMBER, SHIPPING_FIELD_NAMES, Order, OrderItem

MAX_LINES = 20
MAX_QUANTITY = 20

# New status -> the status the order must be in to move to it.
FORWARD = {
    Order.Status.CONFIRMED: Order.Status.PLACED,
    Order.Status.SHIPPED: Order.Status.CONFIRMED,
    Order.Status.DELIVERED: Order.Status.SHIPPED,
}

# Until an order ships, the customer can cancel it. The store can cancel up to delivery.
CUSTOMER_CANCELLABLE = [Order.Status.PLACED, Order.Status.CONFIRMED]
STORE_CANCELLABLE = [Order.Status.PLACED, Order.Status.CONFIRMED, Order.Status.SHIPPED]


class OrderService:
    """
    Places, reads and changes one store's orders.

    Like the catalog services, every write locks the store's row first, then
    the rows it changes, always in the same order, so concurrent requests
    cannot oversell stock or reuse an order number. Orders are never deleted.
    """

    @staticmethod
    def queryset(client, user=None):

        orders = Order.objects.filter(client=client).prefetch_related("items")

        return orders.filter(user=user) if user else orders

    @classmethod
    def get(cls, client, number, user=None):

        order = cls.queryset(client, user).filter(number=number).first()

        if not order:
            raise NotFound("Order not found.")

        return order

    @classmethod
    def list(cls, client, user=None, status=None, q=None):
        """Newest first. q matches the order number, customer email or phone."""

        orders = cls.queryset(client, user).select_related("user").order_by("-number")

        if status:
            orders = orders.filter(status=status)

        if q:
            query = q.strip().upper().removeprefix("ORD-")
            match = Q(user__email__icontains=q) | Q(shipping_address__phone__icontains=q)

            if query.isdigit():
                match |= Q(number=int(query))

            orders = orders.filter(match)

        return orders

    @classmethod
    @transaction.atomic
    def place(cls, client, user, lines, shipping, note=""):
        """
        Order the given lines, [{"variant_id": ..., "quantity": ...}], and
        reduce their stock. Prices come from the database, never the caller.
        """

        lock_store(client)

        quantities, position = {}, {}

        for index, line in enumerate(lines):
            variant_id = line["variant_id"]
            quantities[variant_id] = quantities.get(variant_id, 0) + line["quantity"]
            position.setdefault(variant_id, index)

        if len(quantities) > MAX_LINES:
            raise ValidationError({"items": [f"An order can have at most {MAX_LINES} different items."]})

        variants = {
            variant.id: variant
            for variant in ProductVariant.objects
            .select_for_update(of=("self",))
            .select_related("product")
            .prefetch_related(StorefrontService.variant_images())
            .filter(client=client, id__in=quantities)
            .order_by("id")
        }

        visible_categories = StorefrontService.visible_category_ids(client)
        problems = {}

        for variant_id, quantity in quantities.items():
            variant = variants.get(variant_id)

            if (
                not variant
                or variant.status != ProductVariant.Status.ACTIVE
                or variant.product.status != Product.Status.ACTIVE
                or variant.product.category_id not in visible_categories
            ):
                message = "This item is no longer available."
            elif quantity > MAX_QUANTITY:
                message = f"You can order at most {MAX_QUANTITY} of an item."
            elif variant.stock_quantity == 0:
                message = "Out of stock."
            elif quantity > variant.stock_quantity:
                message = f"Only {variant.stock_quantity} left."
            else:
                continue

            problems[str(position[variant_id])] = {"quantity": [message]}

        if problems:
            raise ValidationError({"items": problems})

        total = Decimal("0.00")
        purchases = []

        for variant_id, quantity in quantities.items():
            variant = variants[variant_id]
            line_total = variant.price * quantity
            total += line_total
            purchases.append((variant, quantity, line_total))

        last = Order.objects.filter(client=client).aggregate(last=Max("number"))["last"]

        order = save_checked(
            Order(
                client=client,
                user=user,
                number=FIRST_ORDER_NUMBER if last is None else last + 1,
                note=note,
                subtotal=total,
                total=total,
                shipping_address={key: shipping.get(flat, "") for key, flat in SHIPPING_FIELD_NAMES.items()},
            )
        )

        for variant, quantity, line_total in purchases:
            picture = StorefrontService.variant_image(variant)

            save_checked(
                OrderItem(
                    client=client,
                    order=order,
                    variant=variant,
                    product_name=variant.product.name,
                    sku=variant.sku,
                    options=variant.options,
                    image=picture.image.name if picture else "",
                    unit_price=variant.price,
                    quantity=quantity,
                    line_total=line_total,
                )
            )

            variant.stock_quantity -= quantity
            save_checked(variant)

        order = cls.get(client, order.number)
        cls._email_after_commit(order, "placed")

        return order

    @classmethod
    @transaction.atomic
    def cancel(cls, client, number, user=None):
        """
        Cancel an order and return its stock. With a user, only that
        customer's order, and only until it ships.
        """

        lock_store(client)

        order = cls._lock(client, number, user)
        allowed = CUSTOMER_CANCELLABLE if user else STORE_CANCELLABLE

        if order.status not in allowed:
            raise ValidationError({"status": ["This order can no longer be cancelled."]})

        items = [item for item in order.items.all() if item.variant_id]

        variants = {
            variant.id: variant
            for variant in ProductVariant.objects
            .select_for_update()
            .filter(client=client, id__in=[item.variant_id for item in items])
            .order_by("id")
        }

        for item in items:
            variant = variants[item.variant_id]
            variant.stock_quantity += item.quantity
            save_checked(variant)

        order.status = Order.Status.CANCELLED
        order.cancelled_at = timezone.now()
        save_checked(order)

        order = cls.get(client, number)
        cls._email_after_commit(order, "cancelled")

        return order

    @classmethod
    @transaction.atomic
    def advance(cls, client, number, status):
        """Move an order one step: confirmed, shipped or delivered."""

        lock_store(client)

        order = cls._lock(client, number)

        if status not in FORWARD:
            raise ValidationError({"status": ["Choose confirmed, shipped or delivered."]})

        if order.status != FORWARD[status]:
            raise ValidationError(
                {"status": [f"A {order.status.lower()} order cannot be marked {status.lower()}."]}
            )

        order.status = status
        save_checked(order)

        return cls.get(client, number)

    @classmethod
    @transaction.atomic
    def mark_paid(cls, client, number):

        lock_store(client)

        order = cls._lock(client, number)

        if order.status == Order.Status.CANCELLED:
            raise ValidationError({"payment_status": ["A cancelled order cannot be paid."]})

        if order.payment_status == Order.PaymentStatus.PAID:
            raise ValidationError({"payment_status": ["This order is already paid."]})

        order.payment_status = Order.PaymentStatus.PAID
        order.paid_at = timezone.now()
        save_checked(order)

        return cls.get(client, number)

    @staticmethod
    def _email_after_commit(order, event):
        """Only once the order is really saved, and never able to fail it."""

        transaction.on_commit(lambda: send_order_email(order, event))

    @classmethod
    def _lock(cls, client, number, user=None):

        orders = Order.objects.select_for_update().filter(client=client, number=number)

        if user:
            orders = orders.filter(user=user)

        order = orders.first()

        if not order:
            raise NotFound("Order not found.")

        return order
