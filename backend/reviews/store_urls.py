from django.urls import path

from .views import MyReviewView, ProductReviewListView


# Mounted under /api/store/.
urlpatterns = [
    path("products/<slug:slug>/reviews/", ProductReviewListView.as_view(), name="store-product-reviews"),
    path("products/<slug:slug>/reviews/mine/", MyReviewView.as_view(), name="store-my-review"),
]
