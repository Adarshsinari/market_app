from rest_framework import serializers

from .models import Category
from .product_serializers import check_image_file


class CategorySerializer(serializers.ModelSerializer):

    parent_id = serializers.IntegerField(read_only=True, allow_null=True)
    image = serializers.SerializerMethodField()

    def get_image(self, category):
        return category.image.url if category.image else None

    class Meta:
        model = Category
        fields = [
            "id",
            "parent_id",
            "name",
            "slug",
            "image",
            "sort_order",
            "status",
        ]


class CategoryImageSerializer(serializers.Serializer):

    image = serializers.ImageField()

    def validate_image(self, value):
        return check_image_file(value)


class CategoryWriteSerializer(serializers.Serializer):
    """
    Shape checks only. Rules that depend on other rows (parent, slug, depth)
    are checked by CategoryService while it holds the store lock.
    """

    name = serializers.CharField(max_length=300)

    # null moves a category to the top level.
    parent_id = serializers.IntegerField(required=False, allow_null=True)

    slug = serializers.SlugField(max_length=255, required=False)

    sort_order = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=2147483647,
    )

    status = serializers.ChoiceField(
        choices=Category.Status.choices,
        required=False,
    )

    def validate_slug(self, value):
        return value.lower()
