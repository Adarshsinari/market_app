from rest_framework import status
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView

from rest_framework.parsers import FormParser, MultiPartParser

from .category_image_services import CategoryImageService
from .serializers import CategoryImageSerializer, CategorySerializer, CategoryWriteSerializer
from .services import CategoryService


class CategoryListCreateView(StoreAdminAPIView):
    """GET and POST /api/admin/categories/"""

    def get(self, request):
        children = CategoryService.tree(request.client)

        def serialize(parent_id):
            return [
                {
                    **CategorySerializer(category).data,
                    "children": serialize(category.id),
                }
                for category in children.get(parent_id, [])
            ]

        return Response(
            {
                "message": "Categories retrieved successfully.",
                "data": serialize(None),
            }
        )

    def post(self, request):
        serializer = CategoryWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        category = CategoryService.create(request.client, serializer.validated_data)

        return Response(
            {
                "message": "Category created successfully.",
                "data": CategorySerializer(category).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CategoryDetailView(StoreAdminAPIView):
    """GET, PATCH and DELETE (sets INACTIVE) /api/admin/categories/<id>/"""

    def get(self, request, category_id):
        category = CategoryService.get(request.client, category_id)

        return Response(
            {
                "message": "Category retrieved successfully.",
                "data": CategorySerializer(category).data,
            }
        )

    def patch(self, request, category_id):
        serializer = CategoryWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        category = CategoryService.update(
            request.client, category_id, serializer.validated_data
        )

        return Response(
            {
                "message": "Category updated successfully.",
                "data": CategorySerializer(category).data,
            }
        )

    def delete(self, request, category_id):
        category = CategoryService.delete(request.client, category_id)

        return Response(
            {
                "message": "Category deactivated successfully.",
                "data": CategorySerializer(category).data,
            }
        )


class CategoryImageView(StoreAdminAPIView):
    """POST (multipart: image) and DELETE /api/admin/categories/<id>/image/"""

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, category_id):
        serializer = CategoryImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        category = CategoryImageService.set(
            request.client, category_id, serializer.validated_data["image"]
        )

        return Response({"message": "Picture saved.", "data": CategorySerializer(category).data})

    def delete(self, request, category_id):
        category = CategoryImageService.set(request.client, category_id, None)

        return Response({"message": "Picture removed.", "data": CategorySerializer(category).data})
