from rest_framework import serializers

from .models import StoreAdmin


class StoreAdminProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = StoreAdmin
        fields = [
            "id",
            "name",
            "email",
            "role",
        ]


class StoreAdminUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = StoreAdmin
        fields = [
            "name",
        ]