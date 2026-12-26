from django.urls import path

from .admin_views import AdminCustomerDetailView, AdminCustomerListView

urlpatterns = [
    path("", AdminCustomerListView.as_view(), name="admin-customers"),
    path("<int:customer_id>/", AdminCustomerDetailView.as_view(), name="admin-customer"),
]
