from django.db import transaction

from .models import StorefrontSettings
from .product_services import save_checked
from .services import lock_store

COLOUR_FIELDS = (
    "background_color", "background_color2", "surface_color", "text_color", "accent_color",
    "header_color", "footer_color", "categories_color", "latest_color", "bestsellers_color",
)
# Choices keep their stored value; "" (or the default) means the built-in look.
FIELDS = COLOUR_FIELDS + ("gradient_direction", "font")


class ThemeService:
    """The store's colours. An empty value means the built-in look."""

    @classmethod
    def current(cls, client):
        # Read only, so the public store page never writes. No row means the defaults.
        settings = StorefrontSettings.objects.filter(client=client).first()

        return cls.present(settings)

    @staticmethod
    def present(settings):
        settings = settings or StorefrontSettings()  # an unsaved row holds the defaults

        return {
            field: getattr(settings, field).lower() if field in COLOUR_FIELDS else getattr(settings, field)
            for field in FIELDS
        } | {
            "logo": settings.logo.url if settings and settings.logo else None,
            "favicon": settings.favicon.url if settings and settings.favicon else None,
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


class ThemeImageService:
    """The logo and favicon. Removing one clears the field and keeps the file."""

    KINDS = ("logo", "favicon")

    @classmethod
    @transaction.atomic
    def set(cls, client, kind, image):
        assert kind in cls.KINDS
        lock_store(client)
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        setattr(settings, kind, image if image is not None else "")
        save_checked(settings)

        return ThemeService.present(settings)
