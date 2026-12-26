from django.urls import path

from .views import AddressDetailView, AddressListCreateView, UserProfileView


urlpatterns = [
    path("me/", UserProfileView.as_view(), name="user-me"),
    path("addresses/", AddressListCreateView.as_view(), name="user-addresses"),
    path("addresses/<int:address_id>/", AddressDetailView.as_view(), name="user-address"),
]