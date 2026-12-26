from rest_framework.permissions import BasePermission

from .models import StoreAdmin


class IsStoreAdmin(BasePermission):
    """Any signed-in admin portal account."""

    def has_permission(self, request, view):
        return isinstance(request.user, StoreAdmin)


class IsClientAdmin(IsStoreAdmin):
    """The admin of a store. The super user has no store data to manage."""

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view)
            and request.user.role == StoreAdmin.Role.ADMIN
        )


class IsSuperUser(IsStoreAdmin):

    def has_permission(self, request, view):
        return (
            super().has_permission(request, view)
            and request.user.role == StoreAdmin.Role.SUPER_USER
        )
