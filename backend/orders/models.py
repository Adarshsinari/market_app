from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from users.validators import phone_validator, pincode_validator

FIRST_ORDER_NUMBER = 1001

# key: (max length, required, validator)
SHIPPING_RULES = {
    "name": (300, True, None),
    "phone": (16, True, phone_validator),
    "line1": (255, True, None),
    "line2": (255, False, None),
    "city": (100, True, None),
    "state": (100, True, None),
    "pincode": (6, True, pincode_validator),
}
SHIPPING_KEYS = list(SHIPPING_RULES)

# The names the API uses for the same parts of the address.
SHIPPING_FIELD_NAMES = {
    "name": "shipping_name",
    "phone": "shipping_phone",
    "line1": "shipping_address_line1",
    "line2": "shipping_address_line2",
    "city": "shipping_city",
    "state": "shipping_state",
    "pincode": "shipping_pincode",
}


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

    # The delivery address as typed at checkout, copied so later edits to a
    # saved address never change an order. Keys: name, phone, line1, line2,
    # city, state, pincode. Shaped and checked by clean().
    shipping_address = models.JSONField(default=dict)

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

        self.check_shipping_address()

    def check_shipping_address(self):
        """Errors are keyed shipping_name, shipping_city, ... the names the API uses."""

        address = self.shipping_address

        if not isinstance(address, dict) or set(address) != set(SHIPPING_KEYS):
            raise ValidationError({"shipping_address": "Address must have exactly: " + ", ".join(SHIPPING_KEYS) + "."})

        errors = {}

        for key, (limit, required, validator) in SHIPPING_RULES.items():
            value = address[key]
            field = SHIPPING_FIELD_NAMES[key]

            if not isinstance(value, str) or len(value) > limit:
                errors[field] = f"Enter at most {limit} characters."
            elif required and not value.strip():
                errors[field] = "This field is required."
            elif value and validator:
                try:
                    validator(value)
                except ValidationError as error:
                    errors[field] = error.messages[0]

        if errors:
            raise ValidationError(errors)

    def _shipping(key):
        return property(lambda self: self.shipping_address.get(key, ""))

    # Read-only shortcuts, so code and the API can say order.shipping_city.
    shipping_name = _shipping("name")
    shipping_phone = _shipping("phone")
    shipping_address_line1 = _shipping("line1")
    shipping_address_line2 = _shipping("line2")
    shipping_city = _shipping("city")
    shipping_state = _shipping("state")
    shipping_pincode = _shipping("pincode")
    del _shipping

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
