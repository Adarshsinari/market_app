from django.urls import path

from .banner_views import BannerDetailView, BannerListCreateView


urlpatterns = [
    path("", BannerListCreateView.as_view(), name="admin-banners"),
    path("<int:banner_id>/", BannerDetailView.as_view(), name="admin-banner"),
]
