from django.urls import path

from .storefront_views import (
    StoreCategoryListView,
    StoreInfoView,
    StoreProductDetailView,
    StoreProductListView,
)

urlpatterns = [
    path("", StoreInfoView.as_view(), name="store-info"),
    path("categories/", StoreCategoryListView.as_view(), name="store-categories"),
    path("products/", StoreProductListView.as_view(), name="store-products"),
    path("products/<slug:slug>/", StoreProductDetailView.as_view(), name="store-product"),
]
