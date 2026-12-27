from django.urls import path

from .views import CategoryDetailView, CategoryImageView, CategoryListCreateView

urlpatterns = [
    path(
        "",
        CategoryListCreateView.as_view(),
        name="admin-categories",
    ),
    path(
        "<int:category_id>/",
        CategoryDetailView.as_view(),
        name="admin-category",
    ),
    path(
        "<int:category_id>/image/",
        CategoryImageView.as_view(),
        name="admin-category-image",
    ),
]
