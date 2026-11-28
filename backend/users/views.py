from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import UserProfileSerializer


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
