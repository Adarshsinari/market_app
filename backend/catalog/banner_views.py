from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView

from .banner_serializers import BannerSerializer, BannerWriteSerializer
from .banner_services import BannerService


class BannerListCreateView(StoreAdminAPIView):
    """GET and POST (multipart) /api/admin/banners/"""

    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        banners = BannerService.queryset(request.client)

        return Response({"data": BannerSerializer(banners, many=True).data})

    def post(self, request):
        serializer = BannerWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        banner = BannerService.create(request.client, serializer.validated_data)

        return Response(
            {"message": "Banner created.", "data": BannerSerializer(banner).data},
            status=status.HTTP_201_CREATED,
        )


class BannerDetailView(StoreAdminAPIView):
    """PATCH (JSON or multipart) and DELETE (hides it) /api/admin/banners/<id>/"""

    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def patch(self, request, banner_id):
        serializer = BannerWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        banner = BannerService.update(request.client, banner_id, serializer.validated_data)

        return Response({"message": "Banner updated.", "data": BannerSerializer(banner).data})

    def delete(self, request, banner_id):
        banner = BannerService.delete(request.client, banner_id)

        return Response({"message": "Banner hidden.", "data": BannerSerializer(banner).data})
