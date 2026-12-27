from django.urls import path

from .theme_views import ThemeView

urlpatterns = [path("", ThemeView.as_view(), name="admin-theme")]
