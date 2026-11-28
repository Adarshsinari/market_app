from rest_framework import serializers

from .otp import OTP_LENGTH


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField(
        max_length=255,
        error_messages={
            "required": "Email is required.",
            "blank": "Email cannot be blank.",
            "invalid": "Enter a valid email address.",
        },
    )

    def validate_email(self, value):
        """Normalize the email."""
        return value.strip().lower()


class SendOTPSerializer(EmailSerializer):
    pass


class VerifyOTPSerializer(EmailSerializer):
    otp = serializers.CharField(min_length=OTP_LENGTH, max_length=OTP_LENGTH)

    def validate_otp(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("OTP must contain only digits.")
        return value


class RefreshTokenSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(
        error_messages={
            "required": "Refresh token is required.",
            "blank": "Refresh token cannot be blank.",
        },
    )
