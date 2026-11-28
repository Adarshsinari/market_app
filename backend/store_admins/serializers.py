from rest_framework import serializers

from .models import StoreAdmin


class StoreAdminUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = StoreAdmin
        fields = [
            "name",
        ]