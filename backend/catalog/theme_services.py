from django.db import transaction

from .models import StorefrontSettings
from .product_services import save_checked
from .services import lock_store

COLOUR_FIELDS = ("background_color", "surface_color", "text_color", "accent_color")
FIELDS = COLOUR_FIELDS + ("font",)


class ThemeService:
    """The store's colours. An empty value means the built-in look."""

    @classmethod
    def current(cls, client):
        # Read only, so the public store page never writes. No row means the defaults.
        settings = StorefrontSettings.objects.filter(client=client).first()

        return cls.present(settings)

    @staticmethod
    def present(settings):
        return {
            field: (getattr(settings, field).lower() if field in COLOUR_FIELDS else getattr(settings, field)) if settings else ""
            for field in FIELDS
        }

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)

        for field in FIELDS:
            setattr(settings, field, data[field])

        save_checked(settings)

        return cls.present(settings)
