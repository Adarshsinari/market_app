from django.urls import path

from .theme_views import ThemeImageView, ThemeView


urlpatterns = [
    path("", ThemeView.as_view(), name="admin-theme"),
    path("logo/", ThemeImageView.as_view(), {"kind": "logo"}, name="admin-theme-logo"),
    path("favicon/", ThemeImageView.as_view(), {"kind": "favicon"}, name="admin-theme-favicon"),
]
