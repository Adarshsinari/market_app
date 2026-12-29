from django.urls import path

from .home_section_views import AdminCustomView


urlpatterns = [path("", AdminCustomView.as_view(), name="admin-custom-section")]
