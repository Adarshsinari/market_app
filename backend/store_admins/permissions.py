from rest_framework.permissions import BasePermission

from .models import StoreAdmin


class IsStoreAdmin(BasePermission):

    def has_permission(self, request, view):
        return isinstance(request.user, StoreAdmin)
