class AuthError(Exception):
    """A login request that cannot be completed. The message is shown to the caller."""


class OTPDeliveryError(Exception):
    """The OTP email could not be sent."""
