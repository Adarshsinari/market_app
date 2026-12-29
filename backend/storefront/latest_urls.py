from django.urls import path

from .home_section_views import AdminLatestView


urlpatterns = [path("", AdminLatestView.as_view(), name="admin-latest")]
