from django.urls import path

from .views import (
    LogoutView,
    RefreshTokenView,
    SendOTPView,
    VerifyOTPView,
)

urlpatterns = [
    path(
        "send-otp/",
        SendOTPView.as_view(),
        name="send-otp",
    ),
    path(
        "verify-otp/",
        VerifyOTPView.as_view(),
        name="verify-otp",
    ),
    path(
        "refresh/", 
        RefreshTokenView.as_view(),
        name="refresh-token",
    ),
    path(
        "logout/",
        LogoutView.as_view(),
        name="logout",
    ),
]