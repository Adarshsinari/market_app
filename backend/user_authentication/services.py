from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from users.models import User

from .emails import send_otp_email
from .exceptions import AuthError, OTPDeliveryError
from .models import OtpVerification, RefreshToken
from .otp import (
    generate_otp,
    get_expiry_time,
    hash_otp,
    is_expired,
    verify_otp,
)
from .tokens import JWTService


MAX_OTP_ATTEMPTS = 5


class LoginOTPService:
    """Sends and verifies email login codes."""

    @staticmethod
    @transaction.atomic
    def send(client, email):
        """
        Create the user if needed and email them a new OTP.
        Everything is rolled back if the email cannot be sent.
        """

        user, _ = User.objects.get_or_create(
            client=client,
            email=email,
            defaults={"status": User.Status.ACTIVE},
        )

        if user.status != User.Status.ACTIVE:
            raise AuthError("Account is not active.")

        # Lock the user row so parallel requests cannot both create an OTP.
        User.objects.select_for_update().get(id=user.id)

        pending = OtpVerification.objects.filter(
            user=user,
            purpose=OtpVerification.Purpose.LOGIN,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
        ).exists()

        if pending:
            raise AuthError("OTP already sent. Please wait before requesting another.")

        otp = generate_otp()

        OtpVerification.objects.create(
            user=user,
            client=client,
            otp_hash=hash_otp(otp),
            purpose=OtpVerification.Purpose.LOGIN,
            expires_at=get_expiry_time(),
        )

        if not send_otp_email(email=email, otp=otp):
            raise OTPDeliveryError("Unable to send OTP email.")

    @staticmethod
    def verify(client, email, otp):
        """
        Check the OTP and log the user in.
        Returns the user and a new token pair.
        """

        user = User.objects.filter(
            client=client,
            email=email,
            status=User.Status.ACTIVE,
        ).first()

        if not user:
            raise AuthError("Invalid OTP")

        # Errors are raised after the transaction commits, otherwise the
        # incremented attempt counter would be rolled back.
        with transaction.atomic():

            record = (
                OtpVerification.objects
                .select_for_update()
                .filter(
                    client=client,
                    user=user,
                    purpose=OtpVerification.Purpose.LOGIN,
                )
                .order_by("-created_at")
                .first()
            )

            error = LoginOTPService._check(record, otp)

            if not error:
                now = timezone.now()

                record.used_at = record.updated_at = now
                record.save(update_fields=["used_at", "updated_at"])

                user.last_login_at = now
                user.save(update_fields=["last_login_at"])

                tokens = TokenService.issue(user, client)

        if error:
            raise AuthError(error)

        return {"user": user, **tokens}

    @staticmethod
    def _check(record, otp):
        """
        Return why the OTP is rejected, or None if it is valid.
        A wrong code is counted against the record.
        """

        if not record or record.used_at:
            return "Invalid OTP"

        if record.attempts >= MAX_OTP_ATTEMPTS:
            return (
                "Maximum OTP attempts exceeded. "
                "Please wait for this OTP to expire and request a new one."
            )

        if is_expired(record.expires_at):
            return "OTP expired"

        if not verify_otp(otp, record.otp_hash):
            record.attempts += 1
            record.updated_at = timezone.now()
            record.save(update_fields=["attempts", "updated_at"])
            return "Invalid OTP"

        return None


class TokenService:
    """Issues, rotates and revokes tokens."""

    @staticmethod
    def issue(user, client):

        refresh_token = JWTService.generate_refresh_token()

        RefreshToken.objects.create(
            user=user,
            client=client,
            token_hash=JWTService.hash_refresh_token(refresh_token),
            expires_at=JWTService.get_refresh_token_expiry(),
        )

        return {
            "access_token": JWTService.generate_access_token(user),
            "refresh_token": refresh_token,
        }

    @staticmethod
    @transaction.atomic
    def refresh(refresh_token, client):
        """Revoke the given refresh token and issue a new pair."""

        record = (
            TokenService._active_tokens(refresh_token, client)
            .select_for_update(of=("self",))
            .select_related("user")
            .first()
        )

        if not record:
            raise AuthenticationFailed("Invalid refresh token.")

        if record.user.status != User.Status.ACTIVE:
            raise AuthenticationFailed("Account is not active.")

        if record.expires_at <= timezone.now():
            raise AuthenticationFailed("Refresh token has expired.")

        record.revoked = True
        record.save(update_fields=["revoked", "updated_at"])

        return TokenService.issue(record.user, client)

    @staticmethod
    def revoke(refresh_token, client):
        """Unknown or already revoked tokens are ignored."""

        TokenService._active_tokens(refresh_token, client).update(
            revoked=True,
            updated_at=timezone.now(),
        )

    @staticmethod
    def _active_tokens(refresh_token, client):

        return RefreshToken.objects.filter(
            token_hash=JWTService.hash_refresh_token(refresh_token),
            client=client,
            revoked=False,
        )
