from rest_framework import serializers
from rest_framework.response import Response

from store_admins.views import StoreAdminAPIView
from user_authentication.views import PublicAPIView

from .policy_services import PolicyService


def present(slug, title, policy):
    content = policy.content if policy else ""

    return {
        "slug": slug,
        "title": title,
        "content": content,
        "published": bool(content),
        "updated_at": policy.updated_at if policy else None,
    }


class PolicyWriteSerializer(serializers.Serializer):
    # Plain text. An empty text unpublishes the page.
    content = serializers.CharField(max_length=50000, allow_blank=True, trim_whitespace=False)


class StorePolicyView(PublicAPIView):
    """GET /api/store/policies/<slug>/"""

    def get(self, request, slug):
        title, policy = PolicyService.get(request.client, slug)

        return Response({"data": present(slug, title, policy)})


class AdminPolicyListView(StoreAdminAPIView):
    """GET /api/admin/policies/"""

    def get(self, request):
        return Response({"data": [present(*row) for row in PolicyService.all(request.client)]})


class AdminPolicyDetailView(StoreAdminAPIView):
    """PUT /api/admin/policies/<slug>/ with {"content": "..."}"""

    def put(self, request, slug):
        serializer = PolicyWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        title, policy = PolicyService.save(request.client, slug, serializer.validated_data["content"])

        return Response({"message": "Policy saved.", "data": present(slug, title, policy)})
