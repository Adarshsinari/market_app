from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .address_services import AddressService
from .serializers import AddressSerializer, AddressWriteSerializer, UserProfileSerializer


class UserProfileView(APIView):
    """GET and PATCH /api/users/me/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)

        return Response(
            {
                "message": "User retrieved successfully.",
                "data": serializer.data,
            }
        )

    def patch(self, request):
        serializer = UserProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_at=timezone.now())

        return Response(
            {
                "message": "User updated successfully.",
                "data": serializer.data,
            }
        )


class AddressListCreateView(APIView):
    """GET and POST /api/users/addresses/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "message": "Addresses retrieved successfully.",
                "data": AddressSerializer(AddressService.list(request.user), many=True).data,
            }
        )

    def post(self, request):
        serializer = AddressWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        address = AddressService.create(request.user, serializer.validated_data)

        return Response(
            {
                "message": "Address saved successfully.",
                "data": AddressSerializer(address).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AddressDetailView(APIView):
    """GET, PATCH and DELETE /api/users/addresses/<id>/"""

    permission_classes = [IsAuthenticated]

    def get(self, request, address_id):
        address = AddressService.get(request.user, address_id)

        return Response(
            {
                "message": "Address retrieved successfully.",
                "data": AddressSerializer(address).data,
            }
        )

    def patch(self, request, address_id):
        serializer = AddressWriteSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        address = AddressService.update(request.user, address_id, serializer.validated_data)

        return Response(
            {
                "message": "Address updated successfully.",
                "data": AddressSerializer(address).data,
            }
        )

    def delete(self, request, address_id):
        AddressService.delete(request.user, address_id)

        return Response({"message": "Address removed successfully."})
