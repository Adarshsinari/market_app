from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from users.validators import phone_validator, pincode_validator

FIRST_ORDER_NUMBER = 1001

class Order(models.Model):

    class Status(models.TextChoices):
        PLACED = "PLACED"
        CONFIRMED = "CONFIRMED"
        SHIPPED = "SHIPPED"
        DELIVERED = "DELIVERED"
        CANCELLED = "CANCELLED"

    class PaymentMethod(models.TextChoices):
        COD = "COD"

    class PaymentStatus(models.TextChoices):
        UNPAID = "UNPAID"
        PAID = "PAID"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="orders",
    )

    # RESTRICT keeps a customer's orders from being lost with the customer,
    # but still lets a whole store be deleted.
    user = models.ForeignKey(
        "users.User",
        db_column="user_id",
        on_delete=models.RESTRICT,
        related_name="orders",
    )

    # Numbered 1001, 1002, ... within a store. Shown to people as ORD-1001.
    number = models.PositiveIntegerField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PLACED,
    )

    payment_method = models.CharField(
        max_length=10,
        choices=PaymentMethod.choices,
        default=PaymentMethod.COD,
    )

    payment_status = models.CharField(
        max_length=10,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
    )

    shipping_name = models.CharField(max_length=300)

    shipping_phone = models.CharField(max_length=16, validators=[phone_validator])

    shipping_address_line1 = models.CharField(max_length=255)

    shipping_address_line2 = models.CharField(max_length=255, blank=True)

    shipping_city = models.CharField(max_length=100)

    shipping_state = models.CharField(max_length=100)

    shipping_pincode = models.CharField(max_length=6, validators=[pincode_validator])

    note = models.TextField(blank=True)

    # There are no taxes or delivery fees yet, so total equals subtotal.
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    total = models.DecimalField(max_digits=12, decimal_places=2)

    paid_at = models.DateTimeField(null=True, blank=True)

    cancelled_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "orders"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "number"],
                name="orders_client_id_number_unique",
            ),
            models.CheckConstraint(
                condition=Q(subtotal__gte=0) & Q(total__gte=0),
                name="orders_amounts_not_negative",
            ),
        ]

    def clean(self):

        if self.user_id and self.user.client_id != self.client_id:
            raise ValidationError({"user": "Customer belongs to another store."})

    @property
    def reference(self):
        return f"ORD-{self.number}"

    def __str__(self):
        return self.reference


class OrderItem(models.Model):
    """
    One line of an order. It copies the name, SKU, options and price at the
    time of purchase, so later edits to the product never change an order.
    """

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="order_items",
    )

    order = models.ForeignKey(
        Order,
        db_column="order_id",
        on_delete=models.CASCADE,
        related_name="items",
    )

    # Kept for returning stock when an order is cancelled.
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        db_column="variant_id",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    product_name = models.CharField(max_length=300)

    sku = models.CharField(max_length=100)

    options = models.JSONField(default=dict, blank=True)

    # Storage name of the picture shown at purchase. Product images are never
    # deleted (only hidden), so it keeps working. Empty for no picture.
    image = models.CharField(max_length=500, blank=True)

    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    quantity = models.PositiveIntegerField()

    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "order_items"

        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="order_items_quantity_positive",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0) & Q(line_total__gte=0),
                name="order_items_amounts_not_negative",
            ),
        ]

    def clean(self):

        errors = {}

        if self.order_id and self.order.client_id != self.client_id:
            errors["order"] = "Order belongs to another store."

        if self.variant_id and self.variant.client_id != self.client_id:
            errors["variant"] = "Variant belongs to another store."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.sku} x {self.quantity}"
