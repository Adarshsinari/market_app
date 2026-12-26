from django.urls import path

from .product_views import (
    ImageDetailView,
    ImageUploadView,
    ProductDetailView,
    ProductListCreateView,
    VariantCreateView,
    VariantDetailView,
)

urlpatterns = [
    path(
        "",
        ProductListCreateView.as_view(),
        name="admin-products",
    ),
    path(
        "<int:product_id>/",
        ProductDetailView.as_view(),
        name="admin-product",
    ),
    path(
        "<int:product_id>/variants/",
        VariantCreateView.as_view(),
        name="admin-product-variants",
    ),
    path(
        "<int:product_id>/variants/<int:variant_id>/",
        VariantDetailView.as_view(),
        name="admin-product-variant",
    ),
    path(
        "<int:product_id>/images/",
        ImageUploadView.as_view(),
        name="admin-product-images",
    ),
    path(
        "<int:product_id>/images/<int:image_id>/",
        ImageDetailView.as_view(),
        name="admin-product-image",
    ),
]
