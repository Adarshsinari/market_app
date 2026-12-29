from django.urls import path

from .bestseller_views import BestsellerView


urlpatterns = [
    path("", BestsellerView.as_view(), name="admin-bestsellers"),
]
