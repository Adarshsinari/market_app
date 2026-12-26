from django.urls import path

from .views import (
    CartCheckView,
    CustomerOrderCancelView,
    CustomerOrderDetailView,
    CustomerOrderListView,
)

urlpatterns = [
    path("cart/check/", CartCheckView.as_view(), name="store-cart-check"),
    path("orders/", CustomerOrderListView.as_view(), name="store-orders"),
    path("orders/<int:number>/", CustomerOrderDetailView.as_view(), name="store-order"),
    path("orders/<int:number>/cancel/", CustomerOrderCancelView.as_view(), name="store-order-cancel"),
]
