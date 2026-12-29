from django.urls import path

from .home_section_views import StoreCategoriesRowView, StoreCustomView, StoreLatestView
from .views import (
    StoreBannerListView,
    StoreBestsellersView,
    StoreCategoryListView,
    StoreHomeView,
    StoreInfoView,
    StoreProductDetailView,
    StoreSimilarProductsView,
    StoreProductListView,
)


urlpatterns = [
    path("", StoreInfoView.as_view(), name="store-info"),
    path("home/", StoreHomeView.as_view(), name="store-home"),
    path("banners/", StoreBannerListView.as_view(), name="store-banners"),
    path("bestsellers/", StoreBestsellersView.as_view(), name="store-bestsellers"),
    path("latest/", StoreLatestView.as_view(), name="store-latest"),
    path("custom/", StoreCustomView.as_view(), name="store-custom"),
    path("categories-section/", StoreCategoriesRowView.as_view(), name="store-categories-section"),
    path("categories/", StoreCategoryListView.as_view(), name="store-categories"),
    path("products/", StoreProductListView.as_view(), name="store-products"),
    path("products/<slug:slug>/", StoreProductDetailView.as_view(), name="store-product"),
    path("products/<slug:slug>/similar/", StoreSimilarProductsView.as_view(), name="store-similar-products"),
]
