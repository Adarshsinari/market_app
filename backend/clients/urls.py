from django.urls import path

from .views import ClientActivateView, ClientAdminView, ClientDetailView, ClientListCreateView

urlpatterns = [
    path("", ClientListCreateView.as_view(), name="admin-clients"),
    path("<int:client_id>/", ClientDetailView.as_view(), name="admin-client"),
    path("<int:client_id>/activate/", ClientActivateView.as_view(), name="admin-client-activate"),
    path("<int:client_id>/admin/", ClientAdminView.as_view(), name="admin-client-admin"),
]
