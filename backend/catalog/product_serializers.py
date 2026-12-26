from rest_framework import serializers

from .models import Product, ProductImage, ProductVariant

MAX_INT = 2147483647

MAX_IMAGE_BYTES = 5 * 1024 * 1024

# What Pillow reports for the decoded file, and the extension we store it under.
IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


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


class ImageSerializer(serializers.ModelSerializer):

    url = serializers.SerializerMethodField()
    variant_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = ProductImage
        fields = ["id", "url", "variant_id", "sort_order", "status"]

    def get_url(self, image):
        return image.image.url


class ProductSerializer(serializers.ModelSerializer):

    category_id = serializers.IntegerField(read_only=True)
    variants = VariantSerializer(many=True, read_only=True)
    images = ImageSerializer(many=True, read_only=True)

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
            "images",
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


def check_image_file(value):
    """Size and real format of an uploaded picture (also used for banners)."""

    if value.size > MAX_IMAGE_BYTES:
        raise serializers.ValidationError("Image must be 5 MB or smaller.")

    # The decoded format counts, not the file name the client sent.
    extension = IMAGE_FORMATS.get(value.image.format)

    if not extension:
        raise serializers.ValidationError("Image must be a JPEG, PNG or WebP file.")

    value.name = f"image.{extension}"

    return value


class ImageUploadSerializer(serializers.Serializer):
    """Shape checks on the file itself. Rules about the product are in the service."""

    image = serializers.ImageField()

    # Empty or missing means the image applies to the whole product.
    variant_id = serializers.IntegerField(required=False, allow_null=True)

    sort_order = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=MAX_INT,
    )

    def validate_image(self, value):
        return check_image_file(value)


class ImageUpdateSerializer(serializers.Serializer):

    variant_id = serializers.IntegerField(required=False, allow_null=True)

    sort_order = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=MAX_INT,
    )
