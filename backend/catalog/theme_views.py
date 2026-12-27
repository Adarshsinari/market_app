from rest_framework import serializers
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView

from .models import StorefrontSettings
from .theme_services import ThemeService


class ThemeWriteSerializer(serializers.Serializer):
    # Shape only; the model checks the "#rrggbb" format.
    background_color = serializers.CharField(max_length=7, allow_blank=True)
    surface_color = serializers.CharField(max_length=7, allow_blank=True)
    text_color = serializers.CharField(max_length=7, allow_blank=True)
    accent_color = serializers.CharField(max_length=7, allow_blank=True)
    font = serializers.ChoiceField(choices=StorefrontSettings.Font.choices, allow_blank=True)


class ThemeView(StoreAdminAPIView):
    """GET and PUT /api/admin/theme/"""

    def get(self, request):
        return Response({"data": ThemeService.current(request.client)})

    def put(self, request):
        serializer = ThemeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response({"message": "Theme saved.", "data": ThemeService.save(request.client, serializer.validated_data)})
