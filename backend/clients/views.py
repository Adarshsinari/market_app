from rest_framework import status
from rest_framework.response import Response

from store_admins.views import SuperUserAPIView

from .models import Client
from .serializers import ClientAdminUpdateSerializer, ClientCreateSerializer, ClientUpdateSerializer, client_data
from .services import ClientAdminService, ClientService


def present(clients):
    ids = [client.id for client in clients]
    counts = ClientService.counts(ids)
    admins = ClientService.admins(ids)

    return [client_data(c, counts[c.id], admins.get(c.id)) for c in clients]


class ClientListCreateView(SuperUserAPIView):
    """GET, POST /api/admin/clients/"""

    def get(self, request):
        clients = ClientService.queryset(
            q=request.query_params.get("q", "").strip() or None,
            status=request.query_params.get("status") or None,
        )

        return Response({"data": present(list(clients))})

    def post(self, request):
        serializer = ClientCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        client = ClientService.create(**serializer.validated_data)

        return Response(
            {"message": "Client created.", "data": present([client])[0]},
            status=status.HTTP_201_CREATED,
        )


class ClientDetailView(SuperUserAPIView):
    """GET, PATCH, DELETE /api/admin/clients/<id>/"""

    def get(self, request, client_id):
        client = ClientService.get(client_id)

        return Response({"data": present([client])[0]})

    def patch(self, request, client_id):
        serializer = ClientUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        client = ClientService.update(client_id, serializer.validated_data)

        return Response({"message": "Client updated.", "data": present([client])[0]})

    def delete(self, request, client_id):
        client = ClientService.set_status(client_id, Client.Status.INACTIVE)

        return Response({"message": "Client deactivated.", "data": present([client])[0]})


class ClientActivateView(SuperUserAPIView):
    """POST /api/admin/clients/<id>/activate/"""

    def post(self, request, client_id):
        client = ClientService.set_status(client_id, Client.Status.ACTIVE)

        return Response({"message": "Client activated.", "data": present([client])[0]})


class ClientAdminView(SuperUserAPIView):
    """PATCH /api/admin/clients/<id>/admin/ — name, email or status of the client's one admin."""

    def patch(self, request, client_id):
        serializer = ClientAdminUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        client = ClientService.get(client_id)
        ClientAdminService.update(client.id, serializer.validated_data)

        return Response({"message": "Admin updated.", "data": present([client])[0]})
