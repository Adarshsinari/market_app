from django.urls import path

from .views import (
    AdminOrderDetailView,
    AdminOrderListView,
    AdminOrderPaidView,
    AdminOrderStatusView,
)

urlpatterns = [
    path("", AdminOrderListView.as_view(), name="admin-orders"),
    path("<int:number>/", AdminOrderDetailView.as_view(), name="admin-order"),
    path("<int:number>/status/", AdminOrderStatusView.as_view(), name="admin-order-status"),
    path("<int:number>/mark-paid/", AdminOrderPaidView.as_view(), name="admin-order-paid"),
]
