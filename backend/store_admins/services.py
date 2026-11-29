import logging

from django.db import transaction

from user_authentication.exceptions import AuthError, OTPDeliveryError
from user_authentication.services import LoginOTPService, TokenService

from .models import StoreAdmin

logger = logging.getLogger(__name__)


class StoreAdminTokenService(TokenService):

    account_field = "store_admin"


class StoreAdminLoginOTPService(LoginOTPService):
    """
    Email OTP login for store admins. Unlike customer login it never creates
    accounts, and it never reveals whether an email belongs to an admin.
    """

    account_model = StoreAdmin
    account_field = "store_admin"
    token_service = StoreAdminTokenService

    @classmethod
    def send(cls, client, email):
        """Email an OTP to an active admin. Otherwise do nothing, silently."""

        admin = StoreAdmin.objects.filter(
            client=client,
            email=email,
            status=StoreAdmin.Status.ACTIVE,
        ).first()

        if not admin:
            return

        try:
            with transaction.atomic():
                cls._send_otp(client, admin)

        except OTPDeliveryError:
            # An error response would show that this admin exists.
            logger.exception("Failed to send store admin login OTP")

    @classmethod
    def verify(cls, client, email, otp):

        try:
            return super().verify(client, email, otp)

        except AuthError:
            # "Expired" or "too many attempts" would show that this admin exists.
            raise AuthError("Invalid OTP")
