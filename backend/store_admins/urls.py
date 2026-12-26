from django.urls import path

from .dashboard import DashboardView
from .views import (
    StoreAdminLogoutView,
    StoreAdminProfileView,
    StoreAdminRefreshTokenView,
    StoreAdminSendOTPView,
    StoreAdminVerifyOTPView,
)

urlpatterns = [
    path(
        "auth/send-otp/",
        StoreAdminSendOTPView.as_view(),
        name="admin-send-otp",
    ),
    path(
        "auth/verify-otp/",
        StoreAdminVerifyOTPView.as_view(),
        name="admin-verify-otp",
    ),
    path(
        "auth/refresh/",
        StoreAdminRefreshTokenView.as_view(),
        name="admin-refresh-token",
    ),
    path(
        "auth/logout/",
        StoreAdminLogoutView.as_view(),
        name="admin-logout",
    ),
    path(
        "me/",
        StoreAdminProfileView.as_view(),
        name="admin-me",
    ),
    path(
        "dashboard/",
        DashboardView.as_view(),
        name="admin-dashboard",
    ),
]
