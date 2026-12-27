from rest_framework import serializers
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView

from .bestseller_services import BestsellerService
from .models import StorefrontSettings
from .storefront_services import BESTSELLER_COUNT


class BestsellerWriteSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    placement = serializers.ChoiceField(choices=StorefrontSettings.Placement.choices)
    # In the order they should appear.
    product_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=50)

    def validate_product_ids(self, ids):
        if len(set(ids)) != len(ids):
            raise serializers.ValidationError("A product can be picked only once.")

        return ids


def present(settings, picks):
    def image(product):
        images = [i for i in product.images.all() if i.status == "ACTIVE"]
        return images[0].image.url if images else None

    return {
        "enabled": settings.bestsellers_enabled,
        "placement": settings.bestsellers_placement,
        "limit": BESTSELLER_COUNT,
        "picks": [
            {"id": p.id, "name": p.name, "status": p.status, "image": image(p)} for p in picks
        ],
    }


class BestsellerView(StoreAdminAPIView):
    """GET and PUT /api/admin/bestsellers/"""

    def get(self, request):
        return Response({"data": present(*BestsellerService.current(request.client))})

    def put(self, request):
        serializer = BestsellerWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = BestsellerService.save(request.client, serializer.validated_data)

        return Response({"message": "Bestsellers saved.", "data": present(*result)})
