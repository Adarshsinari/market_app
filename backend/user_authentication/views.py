import logging

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .exceptions import AuthError, OTPDeliveryError
from .serializers import (
    RefreshTokenSerializer,
    SendOTPSerializer,
    VerifyOTPSerializer,
)
from .services import LoginOTPService, TokenService

logger = logging.getLogger(__name__)


class PublicAPIView(APIView):
    """Base for endpoints that are called without an access token."""

    # An expired access token must not block these endpoints.
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request):
        # Keeps AuthenticationFailed a 401 instead of a 403.
        return "Bearer"

    def validate(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class SendOTPView(PublicAPIView):
    """POST /api/auth/send-otp/"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_send"

    def post(self, request):
        data = self.validate(SendOTPSerializer)

        try:
            LoginOTPService.send(request.client, data["email"])

        except AuthError as exc:
            return Response(
                {"success": False, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except OTPDeliveryError:
            logger.exception("Failed to send login OTP")
            return Response(
                {
                    "success": False,
                    "message": "Something went wrong. Please try again later.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response({"success": True, "message": "OTP sent successfully."})


class VerifyOTPView(PublicAPIView):
    """POST /api/auth/verify-otp/"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        data = self.validate(VerifyOTPSerializer)

        try:
            result = LoginOTPService.verify(request.client, data["email"], data["otp"])

        except AuthError as exc:
            return Response(
                {"message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = result["account"]

        return Response(
            {
                "message": "OTP verified successfully",
                "user": {"id": user.id, "email": user.email},
                "access_token": result["access_token"],
                "refresh_token": result["refresh_token"],
            }
        )


class RefreshTokenView(PublicAPIView):
    """POST /api/auth/refresh/"""

    token_service = TokenService

    def post(self, request):
        data = self.validate(RefreshTokenSerializer)

        return Response(
            self.token_service.refresh(data["refresh_token"], request.client)
        )


class LogoutView(PublicAPIView):
    """POST /api/auth/logout/"""

    token_service = TokenService

    def post(self, request):
        data = self.validate(RefreshTokenSerializer)

        self.token_service.revoke(data["refresh_token"], request.client)

        return Response({"message": "Logged out successfully."})
