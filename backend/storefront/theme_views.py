from rest_framework import serializers
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from catalog.product_serializers import check_image_file
from store_admins.views import StoreAdminAPIView

from .models import StorefrontSettings
from .theme_services import ThemeImageService, ThemeService


class ThemeWriteSerializer(serializers.Serializer):
    # Shape only; the model checks the "#rrggbb" format.
    background_color = serializers.CharField(max_length=7, allow_blank=True)
    banner_width = serializers.ChoiceField(choices=StorefrontSettings.Width.choices)
    sections_width = serializers.ChoiceField(choices=StorefrontSettings.Width.choices)
    gradient_bg_enabled = serializers.BooleanField()
    sections_bg_enabled = serializers.BooleanField()
    gradient_bg_color = serializers.CharField(max_length=7, allow_blank=True)
    gradient_bg_color3 = serializers.CharField(max_length=7, allow_blank=True)
    gradient_bg_direction = serializers.ChoiceField(choices=StorefrontSettings.GradientDirection.choices)
    surface_color = serializers.CharField(max_length=7, allow_blank=True)
    text_color = serializers.CharField(max_length=7, allow_blank=True)
    button_color = serializers.CharField(max_length=7, allow_blank=True)
    categories_color = serializers.CharField(max_length=7, allow_blank=True)
    latest_color = serializers.CharField(max_length=7, allow_blank=True)
    bestsellers_color = serializers.CharField(max_length=7, allow_blank=True)
    custom_color = serializers.CharField(max_length=7, allow_blank=True)


class ThemeView(StoreAdminAPIView):
    """GET and PUT /api/admin/theme/"""

    def get(self, request):
        return Response({"data": ThemeService.current(request.client)})

    def put(self, request):
        serializer = ThemeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response({"message": "Theme saved.", "data": ThemeService.save(request.client, serializer.validated_data)})


class ThemeImageSerializer(serializers.Serializer):
    image = serializers.ImageField()

    def validate_image(self, value):
        return check_image_file(value)


class ThemeImageView(StoreAdminAPIView):
    """POST (multipart: image) and DELETE /api/admin/theme/logo/ and /api/admin/theme/favicon/"""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, kind):
        serializer = ThemeImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = ThemeImageService.set(request.client, kind, serializer.validated_data["image"])

        return Response({"message": "Picture saved.", "data": data})

    def delete(self, request, kind):
        return Response({"message": "Picture removed.", "data": ThemeImageService.set(request.client, kind, None)})
