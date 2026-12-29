import uuid
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


# A storefront colour: "#rrggbb", or empty for the built-in look.
hex_colour = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Use a colour like #1a2b3c.")


def banner_image_path(banner, filename):
    """banners/<store id>/<random name>.<original extension>"""

    return f"banners/{banner.client_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def store_brand_path(settings, filename):
    """brand/<store id>/<random name>.<original extension>"""

    return f"brand/{settings.client_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class Banner(models.Model):
    """A slide on the storefront's home page. Hiding one only marks it INACTIVE."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="banners",
    )

    title = models.CharField(max_length=120, blank=True)

    subtitle = models.CharField(max_length=300, blank=True)

    button_label = models.CharField(max_length=40, blank=True)

    # A path inside the store ("/c/shoes") or a full http(s) address. Blank for no link.
    link = models.CharField(max_length=500, blank=True)

    image = models.ImageField(upload_to=banner_image_path, max_length=500)

    sort_order = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "banners"

    def clean(self):
        link = self.link.strip()

        inside_store = link.startswith("/") and not link.startswith("//")
        outside = link.lower().startswith(("http://", "https://"))

        if link and not (inside_store or outside):
            raise ValidationError(
                {"link": "Use a path such as /c/shoes or an address starting with http:// or https://."}
            )

        if self.button_label and not link:
            raise ValidationError({"link": "Add a link for the button."})

    def __str__(self):
        return self.title


def json_key(column, key):
    """A read/write shortcut to one key of a JSON column, so code can say settings.latest_title."""

    def get(self):
        value = getattr(self, column)

        return value[key] if key in value else self._meta.get_field(column).get_default()[key]

    def put(self, value):
        setattr(self, column, {**getattr(self, column), key: value})

    return property(get, put)


# What each JSON column holds when a store has not chosen anything yet. Empty colours mean the built-in look.
def default_general():
    return {"background_color": "", "surface_color": "", "text_color": "", "button_color": "", "categories_color": ""}


def default_categories():
    return {"enabled": True, "placement": "TOP", "title": ""}


def default_bestsellers():
    return {"enabled": True, "placement": "BOTTOM", "title": "", "color": ""}


def default_latest():
    return {"enabled": True, "placement": "BOTTOM", "title": "", "color": "", "count": 4}


def default_custom():
    return {"enabled": False, "placement": "BOTTOM", "title": "", "color": ""}


class StorefrontSettings(models.Model):
    """
    Choices the admin makes about the store front. One row per store, created when first needed.

    Plain columns hold the logo, favicon, widths, switches and the gradient. The JSON columns hold
    the rest: general (the main colours) and one group per home page row (categories, bestsellers,
    latest, custom: enabled, placement, title, color (not categories), and count for latest). Code reads and writes them
    through the shortcuts below (settings.latest_title), and clean() checks their shape.
    """

    class Placement(models.TextChoices):
        # Where a home page row goes. Rows in the same place show as Categories, Latest, Bestsellers, Custom.
        TOP = "TOP"  # right after the slider
        BOTTOM = "BOTTOM"  # after the slider and the rows at the top

    class LatestCount(models.IntegerChoices):
        FOUR = 4
        EIGHT = 8
        TWELVE = 12

    class GradientDirection(models.TextChoices):
        DOWN = "DOWN"  # top to bottom
        RIGHT = "RIGHT"  # left to right
        DIAGONAL = "DIAGONAL"  # top left to bottom right

    class Width(models.TextChoices):
        NARROW = "NARROW"  # 64rem
        STANDARD = "STANDARD"  # 72rem
        WIDE = "WIDE"  # 96rem, the original width
        FULL = "FULL"  # the whole browser width

    client = models.OneToOneField(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="storefront_settings",
    )

    # background_color, surface_color (header, footer, cards), text_color, button_color (buttons, cart badge)
    # and categories_color (the home page Categories section). Empty means the built-in look.
    general = models.JSONField(default=default_general)

    # The Categories row (the top level categories as tiles): enabled, placement, title. Its colour is
    # general.categories_color.
    categories = models.JSONField(default=default_categories)

    # Rows: bestsellers (up to 8 picks), latest (the newest products) and custom (up to 8 hand picks,
    # Product.custom_position gives their order). title empty = the default title; color is optional.
    bestsellers = models.JSONField(default=default_bestsellers)
    latest = models.JSONField(default=default_latest)
    custom = models.JSONField(default=default_custom)

    # The store's logo (header) and favicon (browser tab). Clearing one keeps the file, like other pictures.
    logo = models.ImageField(upload_to=store_brand_path, max_length=500, blank=True)
    favicon = models.ImageField(upload_to=store_brand_path, max_length=500, blank=True)

    # How wide the home page slider and the home page sections are (the sections are all the rows except the slider).
    banner_width = models.CharField(max_length=10, choices=Width.choices, default=Width.WIDE)
    sections_width = models.CharField(max_length=10, choices=Width.choices, default=Width.WIDE)

    # Switches: the colours are kept when a switch is off, but the store ignores them.
    gradient_bg_enabled = models.BooleanField(default=False)
    sections_bg_enabled = models.BooleanField(default=False)

    # With gradient_bg_color set, the page background fades from general.background_color to it (and on to
    # gradient_bg_color3 when that is set too: at most 3 colours).
    gradient_bg_color = models.CharField(max_length=7, blank=True, default="", validators=[hex_colour])
    # An optional third colour: the gradient then runs background_color, gradient_bg_color, gradient_bg_color3.
    gradient_bg_color3 = models.CharField(max_length=7, blank=True, default="", validators=[hex_colour])
    gradient_bg_direction = models.CharField(max_length=10, choices=GradientDirection.choices, default=GradientDirection.DOWN)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "storefront_settings"

    background_color = json_key("general", "background_color")
    surface_color = json_key("general", "surface_color")
    text_color = json_key("general", "text_color")
    button_color = json_key("general", "button_color")
    categories_color = json_key("general", "categories_color")

    categories_enabled = json_key("categories", "enabled")
    categories_placement = json_key("categories", "placement")
    categories_title = json_key("categories", "title")

    bestsellers_enabled = json_key("bestsellers", "enabled")
    bestsellers_placement = json_key("bestsellers", "placement")
    bestsellers_title = json_key("bestsellers", "title")
    bestsellers_color = json_key("bestsellers", "color")

    latest_enabled = json_key("latest", "enabled")
    latest_placement = json_key("latest", "placement")
    latest_title = json_key("latest", "title")
    latest_color = json_key("latest", "color")
    latest_count = json_key("latest", "count")

    custom_enabled = json_key("custom", "enabled")
    custom_placement = json_key("custom", "placement")
    custom_title = json_key("custom", "title")
    custom_color = json_key("custom", "color")

    def clean(self):
        errors = {}

        for column, make in (
            ("general", default_general),
            ("categories", default_categories),
            ("bestsellers", default_bestsellers),
            ("latest", default_latest),
            ("custom", default_custom),
        ):
            value = getattr(self, column)

            if not isinstance(value, dict) or set(value) != set(make()):
                errors[column] = "Wrong keys. Expected: " + ", ".join(make()) + "."

        if errors:
            raise ValidationError(errors)

        # Errors are keyed by the names the API uses, such as button_color or latest_title.
        for key in default_general():
            self._check_colour(key, self.general[key], errors)

        for column in ("categories", "bestsellers", "latest", "custom"):
            row = getattr(self, column)

            if not isinstance(row["enabled"], bool):
                errors[f"{column}_enabled"] = "Must be true or false."

            if row["placement"] not in self.Placement.values:
                errors[f"{column}_placement"] = "Not a valid place."

            if not isinstance(row["title"], str) or len(row["title"]) > 60:
                errors[f"{column}_title"] = "Enter at most 60 characters."

            if "color" in row:
                self._check_colour(f"{column}_color", row["color"], errors)

        if self.latest["count"] not in self.LatestCount.values:
            errors["latest_count"] = "Choose 4, 8 or 12."

        if self.gradient_bg_color and not self.background_color:
            errors["gradient_bg_color"] = "Pick the first background colour too, to make a gradient."

        if self.gradient_bg_color3 and not self.gradient_bg_color:
            errors["gradient_bg_color3"] = "Pick the second gradient colour first."

        if errors:
            raise ValidationError(errors)

    @staticmethod
    def _check_colour(name, value, errors):
        try:
            if not isinstance(value, str):
                raise ValidationError("Not a colour.")

            if value:
                hex_colour(value)
        except ValidationError as error:
            errors[name] = error.messages[0]
