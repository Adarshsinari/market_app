from django.http import JsonResponse

from .models import Client


class TenantMiddleware:
    """Sets request.client to the store the request belongs to."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        try:
            request.client = self.get_client(request)

        except Client.DoesNotExist:
            return JsonResponse(
                {"message": "Unknown tenant"},
                status=404,
            )

        return self.get_response(request)

    def get_client(self, request):
        # Each store is reached by its own domain; the port is ignored.
        domain = request.get_host().split(":")[0].lower()

        return Client.objects.get(domain=domain, status=Client.Status.ACTIVE)
