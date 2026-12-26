from rest_framework import serializers

from .models import Address, User
from .validators import phone_validator, pincode_validator


class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            "name",
            "phone_number",
        ]

    def validate_phone_number(self, value):
        # Store blank as NULL so it does not collide with the unique constraint.
        if not value:
            if not self.instance.email:
                raise serializers.ValidationError(
                    "Phone number is required for an account without an email."
                )
            return None

        taken = (
            User.objects
            .filter(client=self.instance.client_id, phone_number=value)
            .exclude(id=self.instance.id)
            .exists()
        )

        if taken:
            raise serializers.ValidationError("Phone number is already in use.")

        return value


class AddressSerializer(serializers.ModelSerializer):

    class Meta:
        model = Address
        fields = [
            "id",
            "name",
            "phone",
            "line1",
            "line2",
            "city",
            "state",
            "pincode",
            "is_default",
        ]


class AddressWriteSerializer(serializers.Serializer):
    """Shape checks only. The default and the limit are handled by AddressService."""

    name = serializers.CharField(max_length=300)

    phone = serializers.CharField(max_length=16, validators=[phone_validator])

    line1 = serializers.CharField(max_length=255)

    line2 = serializers.CharField(max_length=255, required=False, allow_blank=True)

    city = serializers.CharField(max_length=100)

    state = serializers.CharField(max_length=100)

    pincode = serializers.CharField(max_length=6, validators=[pincode_validator])

    is_default = serializers.BooleanField(required=False)
