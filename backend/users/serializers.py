from rest_framework import serializers

from .models import User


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
