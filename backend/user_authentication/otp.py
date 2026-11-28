import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone


OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 5


def generate_otp() -> str:
    """
    Generate a cryptographically secure 6-digit OTP.
    Example: 483291
    """
    minimum = 10 ** (OTP_LENGTH - 1)
    maximum = (10 ** OTP_LENGTH) - 1

    return str(secrets.randbelow(maximum - minimum + 1) + minimum)


def hash_otp(otp: str) -> str:
    """
    Hash an OTP before storing it in the database.
    """
    return make_password(otp)


def verify_otp(otp: str, otp_hash: str) -> bool:
    """
    Verify a plain OTP against its hash.
    """
    return check_password(otp, otp_hash)


def get_expiry_time():
    """
    Returns the OTP expiry timestamp.
    """
    return timezone.now() + timedelta(minutes=OTP_EXPIRY_MINUTES)


def is_expired(expires_at) -> bool:
    """
    Check whether the OTP has expired.
    """
    return timezone.now() > expires_at