from rest_framework import serializers

from .models import Product, ProductVariant

MAX_INT = 2147483647


class VariantSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "sku",
            "options",
            "price",
            "compare_at_price",
            "stock_quantity",
            "status",
        ]


class ProductSerializer(serializers.ModelSerializer):

    category_id = serializers.IntegerField(read_only=True)
    variants = VariantSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "category_id",
            "name",
            "slug",
            "description",
            "attributes",
            "status",
            "variants",
            "created_at",
            "updated_at",
        ]


class VariantWriteSerializer(serializers.Serializer):
    """
    Shape checks only. Rules that depend on other rows (SKU and option
    uniqueness) are checked by the services while they hold the store lock.
    """

    sku = serializers.CharField(max_length=100)

    # For example {"size": "M", "color": "Blue"}. Values are not normalised.
    options = serializers.DictField(required=False)

    price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)

    compare_at_price = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        required=False,
        allow_null=True,
    )

    stock_quantity = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=MAX_INT,
    )

    status = serializers.ChoiceField(
        choices=ProductVariant.Status.choices,
        required=False,
    )

    def validate_options(self, value):

        for name, option in value.items():
            if not name.strip():
                raise serializers.ValidationError("Option names cannot be blank.")

            if not isinstance(option, (str, int, float)) or isinstance(option, bool):
                raise serializers.ValidationError(
                    f'Option "{name}" must be text or a number.'
                )

        return value


class ProductWriteSerializer(serializers.Serializer):

    name = serializers.CharField(max_length=300)

    category_id = serializers.IntegerField()

    slug = serializers.SlugField(max_length=255, required=False)

    description = serializers.CharField(required=False, allow_blank=True)

    attributes = serializers.DictField(required=False)

    status = serializers.ChoiceField(choices=Product.Status.choices, required=False)

    def validate_slug(self, value):
        return value.lower()


class ProductCreateSerializer(ProductWriteSerializer):
    """A product is created together with its variants."""

    variants = VariantWriteSerializer(many=True, allow_empty=False)


class ProductFilterSerializer(serializers.Serializer):

    status = serializers.ChoiceField(choices=Product.Status.choices, required=False)

    category_id = serializers.IntegerField(required=False)

    # Matches part of the name or slug.
    q = serializers.CharField(required=False)
