from rest_framework import serializers
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView
from user_authentication.views import PublicAPIView

from .home_section_services import CategoriesRowService, CustomSectionService, LatestService
from .models import StorefrontSettings
from .storefront_serializers import StoreProductCardSerializer
from .storefront_services import CATEGORY_TILE_COUNT, CUSTOM_COUNT, DEFAULT_TITLES, StorefrontService

Placement = StorefrontSettings.Placement


class CategoriesWriteSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    placement = serializers.ChoiceField(choices=Placement.choices)
    title = serializers.CharField(max_length=60, allow_blank=True)
    # In the order they should appear. Empty means every top level category.
    category_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=50)

    def validate_category_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("A category can be picked only once.")

        return ids


class LatestWriteSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    placement = serializers.ChoiceField(choices=Placement.choices)
    # Empty means the default title.
    title = serializers.CharField(max_length=60, allow_blank=True)
    count = serializers.ChoiceField(choices=StorefrontSettings.LatestCount.choices)


class CustomWriteSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    placement = serializers.ChoiceField(choices=Placement.choices)
    title = serializers.CharField(max_length=60, allow_blank=True)
    # In the order they should appear.
    product_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=50)

    def validate_product_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("A product can be picked only once.")

        return ids


def present_categories(settings, picks):
    return {
        "enabled": settings.categories_enabled,
        "placement": settings.categories_placement,
        "title": settings.categories_title,
        "default_title": DEFAULT_TITLES["categories"],
        "limit": CATEGORY_TILE_COUNT,
        "picks": [{"id": c.id, "name": c.name, "status": c.status, "image": c.image.url if c.image else None} for c in picks],
    }


def present_latest(settings):
    return {
        "enabled": settings.latest_enabled,
        "placement": settings.latest_placement,
        "title": settings.latest_title,
        "default_title": DEFAULT_TITLES["latest"],
        "count": settings.latest_count,
        "count_choices": [value for value, _ in StorefrontSettings.LatestCount.choices],
    }


def present_custom(settings, picks):
    def image(product):
        images = [i for i in product.images.all() if i.status == "ACTIVE"]
        return images[0].image.url if images else None

    return {
        "enabled": settings.custom_enabled,
        "placement": settings.custom_placement,
        "title": settings.custom_title,
        "default_title": DEFAULT_TITLES["custom"],
        "limit": CUSTOM_COUNT,
        "picks": [{"id": p.id, "name": p.name, "status": p.status, "image": image(p)} for p in picks],
    }


class AdminCategoriesRowView(StoreAdminAPIView):
    """GET and PUT /api/admin/categories-section/"""

    def get(self, request):
        return Response({"data": present_categories(*CategoriesRowService.current(request.client))})

    def put(self, request):
        serializer = CategoriesWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CategoriesRowService.save(request.client, serializer.validated_data)

        return Response({"message": "Categories saved.", "data": present_categories(*result)})


class AdminLatestView(StoreAdminAPIView):
    """GET and PUT /api/admin/latest/"""

    def get(self, request):
        return Response({"data": present_latest(LatestService.current(request.client))})

    def put(self, request):
        serializer = LatestWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        settings = LatestService.save(request.client, serializer.validated_data)

        return Response({"message": "Latest saved.", "data": present_latest(settings)})


class AdminCustomView(StoreAdminAPIView):
    """GET and PUT /api/admin/custom-section/"""

    def get(self, request):
        return Response({"data": present_custom(*CustomSectionService.current(request.client))})

    def put(self, request):
        serializer = CustomWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CustomSectionService.save(request.client, serializer.validated_data)

        return Response({"message": "Section saved.", "data": present_custom(*result)})


class StoreCategoriesRowView(PublicAPIView):
    """GET /api/store/categories-section/ — the Categories row: whether it shows, its place, title and tiles.

    Read only: no row is written.
    """

    def get(self, request):
        settings = StorefrontSettings.objects.filter(client=request.client).first() or StorefrontSettings()

        return Response(
            {
                "data": {
                    "enabled": settings.categories_enabled,
                    "placement": settings.categories_placement,
                    "title": settings.categories_title or DEFAULT_TITLES["categories"],
                    "categories": [
                        {"id": c.id, "name": c.name, "slug": c.slug, "image": c.image.url if c.image else None}
                        for c in StorefrontService.category_tiles(request.client, settings)
                    ],
                }
            }
        )


class StoreLatestView(PublicAPIView):
    """GET /api/store/latest/ — the newest products, with the row's title and place."""

    def get(self, request):
        settings, products = StorefrontService.latest(request.client)

        return Response(
            {
                "data": {
                    "enabled": settings.latest_enabled,
                    "placement": settings.latest_placement,
                    "title": settings.latest_title or DEFAULT_TITLES["latest"],
                    "products": StoreProductCardSerializer(products, many=True).data,
                }
            }
        )


class StoreCustomView(PublicAPIView):
    """GET /api/store/custom/ — the admin's hand-picked row."""

    def get(self, request):
        settings, products = StorefrontService.custom(request.client)

        return Response(
            {
                "data": {
                    "enabled": settings.custom_enabled,
                    "placement": settings.custom_placement,
                    "title": settings.custom_title or DEFAULT_TITLES["custom"],
                    "products": StoreProductCardSerializer(products, many=True).data,
                }
            }
        )
