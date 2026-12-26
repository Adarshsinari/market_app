from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from user_authentication.exceptions import AuthError
from user_authentication.serializers import SendOTPSerializer, VerifyOTPSerializer
from user_authentication.views import LogoutView, PublicAPIView, RefreshTokenView

from .authentication import StoreAdminJWTAuthentication
from .permissions import IsClientAdmin, IsStoreAdmin, IsSuperUser
from .serializers import StoreAdminProfileSerializer
from .services import StoreAdminLoginOTPService, StoreAdminTokenService


class StoreAdminAPIView(APIView):
    """Base for the store endpoints: a signed-in admin of the current store."""

    authentication_classes = [StoreAdminJWTAuthentication]
    permission_classes = [IsClientAdmin]


class SuperUserAPIView(APIView):
    """Base for the endpoints that manage clients."""

    authentication_classes = [StoreAdminJWTAuthentication]
    permission_classes = [IsSuperUser]


class StoreAdminSendOTPView(PublicAPIView):
    """POST /api/admin/auth/send-otp/"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_send"

    def post(self, request):
        data = self.validate(SendOTPSerializer)

        StoreAdminLoginOTPService.send(request.client, data["email"])

        return Response(
            {
                "success": True,
                "message": (
                    "If this email belongs to an active store admin, "
                    "an OTP has been sent."
                ),
            }
        )


class StoreAdminVerifyOTPView(PublicAPIView):
    """POST /api/admin/auth/verify-otp/"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        data = self.validate(VerifyOTPSerializer)

        try:
            result = StoreAdminLoginOTPService.verify(
                request.client, data["email"], data["otp"]
            )

        except AuthError as exc:
            return Response(
                {"message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "OTP verified successfully",
                "admin": StoreAdminProfileSerializer(result["account"]).data,
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
            }
        )


class StoreAdminRefreshTokenView(RefreshTokenView):
    """POST /api/admin/auth/refresh/"""

    token_service = StoreAdminTokenService


class StoreAdminLogoutView(LogoutView):
    """POST /api/admin/auth/logout/"""

    token_service = StoreAdminTokenService


class StoreAdminProfileView(APIView):
    """GET /api/admin/me/ (either role)"""

    authentication_classes = [StoreAdminJWTAuthentication]
    permission_classes = [IsStoreAdmin]

    def get(self, request):
        return Response(
            {
                "message": "Admin retrieved successfully.",
                "data": StoreAdminProfileSerializer(request.user).data,
            }
        )
