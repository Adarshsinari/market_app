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


class TokenService:
    """
    Issues, rotates and revokes tokens for customers.
    Subclasses set account_field to serve another account type.
    """

    # Foreign key on RefreshToken that holds the account.
    account_field = "user"

    @classmethod
    def issue(cls, account, client):

        refresh_token = JWTService.generate_refresh_token()

        RefreshToken.objects.create(
            client=client,
            token_hash=JWTService.hash_refresh_token(refresh_token),
            expires_at=JWTService.get_refresh_token_expiry(),
            **{cls.account_field: account},
        )

        return {
            "access_token": JWTService.generate_access_token(
                account, f"{cls.account_field}_id"
            ),
            "refresh_token": refresh_token,
        }

    @classmethod
    @transaction.atomic
    def refresh(cls, refresh_token, client):
        """Revoke the given refresh token and issue a new pair."""

        record = (
            cls._active_tokens(refresh_token, client)
            .select_for_update(of=("self",))
            .first()
        )

        if not record:
            raise AuthenticationFailed("Invalid refresh token.")

        account = getattr(record, cls.account_field)

        if account.status != account.Status.ACTIVE:
            raise AuthenticationFailed("Account is not active.")

        if record.expires_at <= timezone.now():
            raise AuthenticationFailed("Refresh token has expired.")

        record.revoked = True
        record.save(update_fields=["revoked", "updated_at"])

        return cls.issue(account, client)

    @classmethod
    def revoke(cls, refresh_token, client):
        """Unknown or already revoked tokens are ignored."""

        cls._active_tokens(refresh_token, client).update(
            revoked=True,
            updated_at=timezone.now(),
        )

    @classmethod
    def _active_tokens(cls, refresh_token, client):
        # Only this account type, so one side cannot use the other's token.
        return RefreshToken.objects.filter(
            token_hash=JWTService.hash_refresh_token(refresh_token),
            client=client,
            revoked=False,
            **{f"{cls.account_field}__isnull": False},
        )


class LoginOTPService:
    """
    Sends and verifies email login codes for customers.
    Subclasses set the class attributes to serve another account type.
    """

    account_model = User
    # Foreign key on OtpVerification that holds the account.
    account_field = "user"
    token_service = TokenService

    @classmethod
    @transaction.atomic
    def send(cls, client, email):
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

        if not cls._send_otp(client, user):
            raise AuthError("OTP already sent. Please wait before requesting another.")

    @classmethod
    def _send_otp(cls, client, account):
        """
        Email a new OTP unless an unused one is still valid, in which case
        return False. Must run inside a transaction.
        """

        # Lock the account row so parallel requests cannot both create an OTP.
        cls.account_model.objects.select_for_update().get(id=account.id)

        pending = OtpVerification.objects.filter(
            purpose=OtpVerification.Purpose.LOGIN,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
            **{cls.account_field: account},
        ).exists()

        if pending:
            return False

        otp = generate_otp()

        OtpVerification.objects.create(
            client=client,
            otp_hash=hash_otp(otp),
            purpose=OtpVerification.Purpose.LOGIN,
            expires_at=get_expiry_time(),
            **{cls.account_field: account},
        )

        if not send_otp_email(email=account.email, otp=otp):
            raise OTPDeliveryError("Unable to send OTP email.")

        return True

    @classmethod
    def verify(cls, client, email, otp):
        """
        Check the OTP and log the account in.
        Returns the account and a new token pair.
        """

        account = cls.account_model.objects.filter(
            client=client,
            email=email,
            status=cls.account_model.Status.ACTIVE,
        ).first()

        if not account:
            raise AuthError("Invalid OTP")

        # Errors are raised after the transaction commits, otherwise the
        # incremented attempt counter would be rolled back.
        with transaction.atomic():

            record = (
                OtpVerification.objects
                .select_for_update()
                .filter(
                    client=client,
                    purpose=OtpVerification.Purpose.LOGIN,
                    **{cls.account_field: account},
                )
                .order_by("-created_at")
                .first()
            )

            error = cls._check(record, otp)

            if not error:
                now = timezone.now()

                record.used_at = record.updated_at = now
                record.save(update_fields=["used_at", "updated_at"])

                account.last_login_at = now
                account.save(update_fields=["last_login_at"])

                tokens = cls.token_service.issue(account, client)

        if error:
            raise AuthError(error)

        return {"account": account, **tokens}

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
