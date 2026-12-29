from rest_framework import serializers

from catalog.models import ProductImage, ProductVariant


LOW_STOCK = 5


class StoreImageSerializer(serializers.ModelSerializer):

    url = serializers.SerializerMethodField()
    variant_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = ProductImage
        fields = ["id", "url", "variant_id"]

    def get_url(self, image):
        return image.image.url


class StoreVariantSerializer(serializers.ModelSerializer):
    """The exact stock count stays private; customers only see whether it is available."""

    in_stock = serializers.SerializerMethodField()
    low_stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = ["id", "sku", "options", "price", "compare_at_price", "in_stock", "low_stock"]

    def get_in_stock(self, variant):
        return variant.stock_quantity > 0

    def get_low_stock(self, variant):
        # "Only a few left" without saying how many.
        return 0 < variant.stock_quantity <= LOW_STOCK


class StoreProductCardSerializer(serializers.Serializer):

    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    price_from = serializers.DecimalField(max_digits=12, decimal_places=2)
    in_stock = serializers.BooleanField()
    image = serializers.SerializerMethodField()
    rating_avg = serializers.SerializerMethodField()
    rating_count = serializers.IntegerField()

    def get_image(self, product):
        images = list(product.images.all())
        return images[0].image.url if images else None

    def get_rating_avg(self, product):
        return round(product.rating_avg, 1) if product.rating_avg is not None else None


class StoreProductSerializer(StoreProductCardSerializer):

    description = serializers.CharField()
    attributes = serializers.DictField()
    images = StoreImageSerializer(many=True)
    variants = StoreVariantSerializer(many=True)
    category_path = serializers.SerializerMethodField()

    def get_category_path(self, product):
        return [
            {"id": category.id, "name": category.name, "slug": category.slug}
            for category in self.context["category_path"]
        ]


class StoreProductFilterSerializer(serializers.Serializer):

    category = serializers.SlugField(required=False)

    q = serializers.CharField(required=False)

    ordering = serializers.ChoiceField(
        choices=["newest", "price_asc", "price_desc", "rating"],
        required=False,
        default="newest",
    )

    min_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False)

    max_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False)

    in_stock = serializers.BooleanField(required=False, default=False)
