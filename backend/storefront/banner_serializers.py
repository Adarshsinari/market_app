from rest_framework import serializers

from catalog.product_serializers import MAX_INT, check_image_file

from .models import Banner


class BannerSerializer(serializers.ModelSerializer):

    image = serializers.SerializerMethodField()

    class Meta:
        model = Banner
        fields = ["id", "title", "subtitle", "button_label", "link", "image", "sort_order", "status"]

    def get_image(self, banner):
        return banner.image.url


class StoreBannerSerializer(BannerSerializer):
    """What shoppers see: no status or ordering."""

    class Meta(BannerSerializer.Meta):
        fields = ["id", "title", "subtitle", "button_label", "link", "image"]


class BannerWriteSerializer(serializers.Serializer):
    """Shape checks only; the link rule and the limit are in the model and service."""

    title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    subtitle = serializers.CharField(max_length=300, required=False, allow_blank=True)
    button_label = serializers.CharField(max_length=40, required=False, allow_blank=True)
    link = serializers.CharField(max_length=500, required=False, allow_blank=True)
    image = serializers.ImageField()
    sort_order = serializers.IntegerField(required=False, min_value=0, max_value=MAX_INT)
    status = serializers.ChoiceField(choices=Banner.Status.choices, required=False)

    def validate_image(self, value):
        return check_image_file(value)
