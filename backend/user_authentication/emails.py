import logging

from django.conf import settings
from django.core.mail import send_mail

from .otp import OTP_EXPIRY_MINUTES

logger = logging.getLogger(__name__)


def send_otp_email(email: str, otp: str) -> bool:
    """
    Send OTP email.

    Returns:
        True if email was sent successfully.
        False otherwise.
    """

    subject = "Your Login OTP"

    message = f"""
Hello,

Your One-Time Password (OTP) is:

{otp}

This OTP is valid for {OTP_EXPIRY_MINUTES} minutes.

If you did not request this OTP, please ignore this email.

Regards,
Support Team
"""

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        return True

    except Exception:
        logger.exception("Failed to send OTP email to %s", email)
        return False