from rest_framework import serializers

from .models import Client


class ClientCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=300)
    email = serializers.EmailField(max_length=255)
    domain = serializers.CharField(max_length=255)
    admin_name = serializers.CharField(max_length=300)
    admin_email = serializers.EmailField(max_length=255)


class ClientUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=300, required=False)
    email = serializers.EmailField(max_length=255, required=False)
    domain = serializers.CharField(max_length=255, required=False)


class ClientAdminUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=300, required=False)
    email = serializers.EmailField(max_length=255, required=False)
    status = serializers.ChoiceField(choices=["ACTIVE", "INACTIVE"], required=False)


def client_data(client, counts, admin):
    """One client for the API; counts and admin come from ClientService."""
    return {
        "id": client.id,
        "name": client.name,
        "email": client.email,
        "domain": client.domain,
        "status": client.status,
        "created_at": client.created_at,
        "counts": counts,
        "admin": None
        if admin is None
        else {
            "id": admin.id,
            "name": admin.name,
            "email": admin.email,
            "status": admin.status,
            "last_login_at": admin.last_login_at,
        },
    }
