from django.core.files.storage import default_storage
from rest_framework import serializers

from users.validators import phone_validator, pincode_validator

from .models import Order, OrderItem
from .services import MAX_LINES


def image_url(name):
    return default_storage.url(name) if name else None


class OrderItemSerializer(serializers.ModelSerializer):

    image = serializers.SerializerMethodField()

    def get_image(self, item):
        return image_url(item.image)

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "variant_id",
            "product_name",
            "sku",
            "options",
            "image",
            "unit_price",
            "quantity",
            "line_total",
        ]


class OrderSerializer(serializers.ModelSerializer):

    reference = serializers.CharField(read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "number",
            "reference",
            "status",
            "payment_method",
            "payment_status",
            "shipping_name",
            "shipping_phone",
            "shipping_address_line1",
            "shipping_address_line2",
            "shipping_city",
            "shipping_state",
            "shipping_pincode",
            "note",
            "subtotal",
            "total",
            "items",
            "paid_at",
            "cancelled_at",
            "created_at",
        ]


class OrderSummarySerializer(serializers.ModelSerializer):
    """A row in an order list."""

    reference = serializers.CharField(read_only=True)
    item_count = serializers.SerializerMethodField()
    thumbnails = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "number",
            "reference",
            "status",
            "payment_status",
            "total",
            "item_count",
            "thumbnails",
            "created_at",
        ]

    def get_thumbnails(self, order):
        """Up to three different pictures from the order's items."""
        names = list(dict.fromkeys(item.image for item in order.items.all() if item.image))

        return [image_url(name) for name in names[:3]]

    def get_item_count(self, order):
        return sum(item.quantity for item in order.items.all())


class AdminOrderSerializer(OrderSerializer):

    customer = serializers.SerializerMethodField()

    class Meta(OrderSerializer.Meta):
        fields = OrderSerializer.Meta.fields + ["customer"]

    def get_customer(self, order):
        user = order.user

        return {"id": user.id, "name": user.name, "email": user.email, "phone_number": user.phone_number}


class AdminOrderSummarySerializer(OrderSummarySerializer):

    customer_email = serializers.CharField(source="user.email", read_only=True)

    class Meta(OrderSummarySerializer.Meta):
        fields = OrderSummarySerializer.Meta.fields + ["customer_email", "shipping_name"]


class CartLineSerializer(serializers.Serializer):

    variant_id = serializers.IntegerField(min_value=1)

    quantity = serializers.IntegerField(min_value=1, max_value=1000)


class CartSerializer(serializers.Serializer):

    items = CartLineSerializer(many=True, allow_empty=False, max_length=MAX_LINES * 5)


class PlaceOrderSerializer(CartSerializer):
    """Shape checks only. Prices and stock are checked by OrderService."""

    shipping_name = serializers.CharField(max_length=300)

    shipping_phone = serializers.CharField(max_length=16, validators=[phone_validator])

    shipping_address_line1 = serializers.CharField(max_length=255)

    shipping_address_line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)

    shipping_city = serializers.CharField(max_length=100)

    shipping_state = serializers.CharField(max_length=100)

    shipping_pincode = serializers.CharField(max_length=6, validators=[pincode_validator])

    note = serializers.CharField(max_length=1000, required=False, allow_blank=True)


class OrderFilterSerializer(serializers.Serializer):

    status = serializers.ChoiceField(choices=Order.Status.choices, required=False)

    q = serializers.CharField(required=False)


class OrderStatusSerializer(serializers.Serializer):

    status = serializers.ChoiceField(choices=Order.Status.choices)
