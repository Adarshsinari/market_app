from django.urls import path

from .home_section_views import AdminCategoriesRowView


urlpatterns = [path("", AdminCategoriesRowView.as_view(), name="admin-categories-section")]
