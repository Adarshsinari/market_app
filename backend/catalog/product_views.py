from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView

from .product_image_services import ImageService
from .product_serializers import (
    ImageSerializer,
    ImageUpdateSerializer,
    ImageUploadSerializer,
    ProductCreateSerializer,
    ProductFilterSerializer,
    ProductSerializer,
    ProductWriteSerializer,
    VariantSerializer,
    VariantWriteSerializer,
)
from .product_services import ProductService, VariantService


class ProductPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100


class ProductListCreateView(StoreAdminAPIView):
    """GET and POST /api/admin/products/"""

    def get(self, request):
        filters = ProductFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)

        products = ProductService.list(request.client, **filters.validated_data)

        paginator = ProductPagination()
        page = paginator.paginate_queryset(products, request, view=self)

        return Response(
            {
                "message": "Products retrieved successfully.",
                "data": ProductSerializer(page, many=True).data,
                "count": paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
            }
        )

    def post(self, request):
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = dict(serializer.validated_data)
        variants = data.pop("variants")

        product = ProductService.create(request.client, data, variants)

        return Response(
            {
                "message": "Product created successfully.",
                "data": ProductSerializer(product).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ProductDetailView(StoreAdminAPIView):
    """GET, PATCH and DELETE (sets ARCHIVED) /api/admin/products/<id>/"""

    def get(self, request, product_id):
        product = ProductService.get(request.client, product_id)

        return Response(
            {
                "message": "Product retrieved successfully.",
                "data": ProductSerializer(product).data,
            }
        )

    def patch(self, request, product_id):
        serializer = ProductWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        product = ProductService.update(
            request.client, product_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Product updated successfully.",
                "data": ProductSerializer(product).data,
            }
        )

    def delete(self, request, product_id):
        product = ProductService.delete(request.client, product_id)

        return Response(
            {
                "message": "Product archived successfully.",
                "data": ProductSerializer(product).data,
            }
        )


class VariantCreateView(StoreAdminAPIView):
    """POST /api/admin/products/<id>/variants/"""

    def post(self, request, product_id):
        serializer = VariantWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        variant = VariantService.create(
            request.client, product_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Variant created successfully.",
                "data": VariantSerializer(variant).data,
            },
            status=status.HTTP_201_CREATED,
        )


class VariantDetailView(StoreAdminAPIView):
    """GET, PATCH and DELETE (sets INACTIVE) /api/admin/products/<id>/variants/<id>/"""

    def get(self, request, product_id, variant_id):
        variant = VariantService.get(request.client, product_id, variant_id)

        return Response(
            {
                "message": "Variant retrieved successfully.",
                "data": VariantSerializer(variant).data,
            }
        )

    def patch(self, request, product_id, variant_id):
        serializer = VariantWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        variant = VariantService.update(
            request.client, product_id, variant_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Variant updated successfully.",
                "data": VariantSerializer(variant).data,
            }
        )

    def delete(self, request, product_id, variant_id):
        variant = VariantService.delete(request.client, product_id, variant_id)

        return Response(
            {
                "message": "Variant deactivated successfully.",
                "data": VariantSerializer(variant).data,
            }
        )


class ImageUploadView(StoreAdminAPIView):
    """POST /api/admin/products/<id>/images/ (multipart: image, variant_id, sort_order)"""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, product_id):
        serializer = ImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        image = ImageService.create(
            request.client, product_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Image uploaded successfully.",
                "data": ImageSerializer(image).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ImageDetailView(StoreAdminAPIView):
    """PATCH and DELETE (sets INACTIVE) /api/admin/products/<id>/images/<id>/"""

    def patch(self, request, product_id, image_id):
        serializer = ImageUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        image = ImageService.update(
            request.client, product_id, image_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Image updated successfully.",
                "data": ImageSerializer(image).data,
            }
        )

    def delete(self, request, product_id, image_id):
        image = ImageService.delete(request.client, product_id, image_id)

        return Response(
            {
                "message": "Image removed successfully.",
                "data": ImageSerializer(image).data,
            }
        )
