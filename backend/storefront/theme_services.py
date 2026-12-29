from django.db import transaction

from catalog.product_services import save_checked
from catalog.services import lock_store

from .models import StorefrontSettings


COLOUR_FIELDS = (
    "background_color", "gradient_bg_color", "gradient_bg_color3", "surface_color", "text_color", "button_color",
    "categories_color", "latest_color", "bestsellers_color", "custom_color",
)
# Choices keep their stored value; "" (or the default) means the built-in look.
FIELDS = COLOUR_FIELDS + ("gradient_bg_direction", "banner_width", "sections_width")
SWITCHES = ("gradient_bg_enabled", "sections_bg_enabled")
GRADIENT_ONLY = ("gradient_bg_color", "gradient_bg_color3")
SECTION_ONLY = ("categories_color", "latest_color", "bestsellers_color", "custom_color")


class ThemeService:
    """The store's colours. An empty value means the built-in look."""

    @classmethod
    def current(cls, client, public=False):
        # Read only, so the public store page never writes. No row means the defaults.
        settings = StorefrontSettings.objects.filter(client=client).first()
        theme = cls.present(settings)

        if public:
            # What the shopper sees: a colour behind a switch that is off counts as not set.
            for field in GRADIENT_ONLY if not theme["gradient_bg_enabled"] else ():
                theme[field] = ""

            for field in SECTION_ONLY if not theme["sections_bg_enabled"] else ():
                theme[field] = ""

        return theme

    @staticmethod
    def present(settings):
        settings = settings or StorefrontSettings()  # an unsaved row holds the defaults

        return {
            field: getattr(settings, field).lower() if field in COLOUR_FIELDS else getattr(settings, field)
            for field in FIELDS
        } | {name: getattr(settings, name) for name in SWITCHES} | {
            "logo": settings.logo.url if settings and settings.logo else None,
            "favicon": settings.favicon.url if settings and settings.favicon else None,
        }

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)

        for field in FIELDS + SWITCHES:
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
