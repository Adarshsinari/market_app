import uuid
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F, Q


MAX_CATEGORY_DEPTH = 3

# A storefront colour: "#rrggbb", or empty for the built-in look.
hex_colour = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Use a colour like #1a2b3c.")


def product_image_path(image, filename):
    """products/<store id>/<product id>/<random name>.<original extension>"""

    extension = Path(filename).suffix.lower()

    return f"products/{image.client_id}/{image.product_id}/{uuid.uuid4().hex}{extension}"


def banner_image_path(banner, filename):
    """banners/<store id>/<random name>.<original extension>"""

    return f"banners/{banner.client_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def category_image_path(category, filename):
    """categories/<store id>/<random name>.<original extension>"""

    return f"categories/{category.client_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def store_brand_path(settings, filename):
    """brand/<store id>/<random name>.<original extension>"""

    return f"brand/{settings.client_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class Category(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="categories",
    )

    # RESTRICT blocks deleting a category that has subcategories, but still
    # lets a whole store be deleted.
    parent = models.ForeignKey(
        "self",
        db_column="parent_id",
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        related_name="children",
    )

    name = models.CharField(max_length=300)

    slug = models.SlugField(max_length=255)

    # Optional picture for the storefront. Removing it only clears the field; the file is kept.
    image = models.ImageField(upload_to=category_image_path, max_length=500, blank=True)

    sort_order = models.PositiveIntegerField(default=0)

    # Where this category sits among the admin's picks for the home page Categories row
    # (0, 1, 2, ...), or empty when it is not picked. With no picks the row shows every top level category.
    tile_position = models.PositiveIntegerField(null=True, blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "categories"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "slug"],
                name="categories_client_id_slug_unique",
            ),
            models.CheckConstraint(
                condition=Q(parent__isnull=True) | ~Q(parent=F("id")),
                name="categories_parent_not_self",
            ),
        ]

    def clean(self):
        """Check the parent: same store, no loop, at most 3 levels."""

        ancestors = 0
        node = self.parent

        while node:
            if node.client_id != self.client_id:
                raise ValidationError(
                    {"parent": "Parent category belongs to another store."}
                )

            if self.pk and node.pk == self.pk:
                raise ValidationError(
                    {"parent": "A category cannot be placed under itself."}
                )

            ancestors += 1

            if ancestors >= MAX_CATEGORY_DEPTH:
                break

            node = node.parent

        if ancestors + self._height() > MAX_CATEGORY_DEPTH:
            raise ValidationError(
                {"parent": f"Categories can be {MAX_CATEGORY_DEPTH} levels deep at most."}
            )

    def _height(self):
        """Levels in this category's subtree, counting itself."""

        height = 1
        level = [self.pk] if self.pk else []

        while level and height <= MAX_CATEGORY_DEPTH:
            level = list(
                Category.objects
                .filter(parent_id__in=level)
                .values_list("id", flat=True)
            )

            if level:
                height += 1

        return height

    def __str__(self):
        return self.name


class Product(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT"
        ACTIVE = "ACTIVE"
        ARCHIVED = "ARCHIVED"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="products",
    )

    category = models.ForeignKey(
        Category,
        db_column="category_id",
        on_delete=models.RESTRICT,
        related_name="products",
    )

    name = models.CharField(max_length=300)

    slug = models.SlugField(max_length=255)

    description = models.TextField(blank=True)

    # Facts shared by every variant, such as material.
    attributes = models.JSONField(default=dict, blank=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    # Set when the admin picks this product for the Bestsellers section; the
    # number is its place there. Empty when it is not picked.
    bestseller_position = models.PositiveIntegerField(null=True, blank=True)

    # The same for the admin's Custom home page section.
    custom_position = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "products"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "slug"],
                name="products_client_id_slug_unique",
            ),
        ]

    def clean(self):

        if self.category_id and self.category.client_id != self.client_id:
            raise ValidationError(
                {"category": "Category belongs to another store."}
            )

    def __str__(self):
        return self.name


class ProductVariant(models.Model):
    """
    What is actually sold: one combination of options with its own price
    and stock. A product without options has one variant with {}.
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="product_variants",
    )

    product = models.ForeignKey(
        Product,
        db_column="product_id",
        on_delete=models.CASCADE,
        related_name="variants",
    )

    sku = models.CharField(max_length=100)

    # For example {"size": "M", "color": "Blue"}.
    options = models.JSONField(default=dict, blank=True)

    price = models.DecimalField(max_digits=12, decimal_places=2)

    compare_at_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    stock_quantity = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_variants"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "sku"],
                name="product_variants_client_id_sku_unique",
            ),
            models.UniqueConstraint(
                fields=["product", "options"],
                name="product_variants_product_id_options_unique",
            ),
            models.CheckConstraint(
                condition=Q(price__gte=0),
                name="product_variants_price_not_negative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(compare_at_price__isnull=True)
                    | Q(compare_at_price__gte=0)
                ),
                name="product_variants_compare_at_price_not_negative",
            ),
        ]

    def clean(self):

        errors = {}

        if self.product_id and self.product.client_id != self.client_id:
            errors["product"] = "Product belongs to another store."

        if not isinstance(self.options, dict):
            errors["options"] = "Options must be an object of names and values."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.sku


class ProductImage(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="product_images",
    )

    product = models.ForeignKey(
        Product,
        db_column="product_id",
        on_delete=models.CASCADE,
        related_name="images",
    )

    # Empty when the image applies to the whole product.
    variant = models.ForeignKey(
        ProductVariant,
        db_column="variant_id",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="images",
    )

    image = models.ImageField(upload_to=product_image_path, max_length=500)

    sort_order = models.PositiveIntegerField(default=0)

    # Removing an image only marks it INACTIVE; the row and file are kept.
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_images"

    def clean(self):

        errors = {}

        if self.product_id and self.product.client_id != self.client_id:
            errors["product"] = "Product belongs to another store."

        if self.variant_id and self.variant.product_id != self.product_id:
            errors["variant"] = "Variant belongs to another product."

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.image.name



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

    # With gradient_bg_color set, the page background fades from general.background_color to it.
    gradient_bg_color = models.CharField(max_length=7, blank=True, default="", validators=[hex_colour])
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



class ProductReview(models.Model):
    """
    A customer's star rating and comment on a product. One per customer per
    product. The admin hides a review by setting it INACTIVE; the customer can
    delete their own, which really removes it (it is their own words).
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="product_reviews",
    )

    product = models.ForeignKey(
        Product,
        db_column="product_id",
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    user = models.ForeignKey(
        "users.User",
        db_column="user_id",
        on_delete=models.CASCADE,
        related_name="product_reviews",
    )

    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    comment = models.TextField(blank=True, validators=[MaxLengthValidator(1000)])

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_reviews"

        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                name="product_reviews_product_id_user_id_unique",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name="product_reviews_rating_between_1_and_5",
            ),
        ]

        indexes = [
            models.Index(fields=["product", "status"], name="product_reviews_product_status"),
        ]

    def clean(self):
        errors = {}

        if self.product_id and self.product.client_id != self.client_id:
            errors["product"] = "Product belongs to another store."

        if self.user_id and self.user.client_id != self.client_id:
            errors["user"] = "Customer belongs to another store."

        if errors:
            raise ValidationError(errors)


class StorePolicy(models.Model):
    """
    The text of one of a store's policy pages (privacy, refund, terms,
    shipping), written by the admin as plain text. Empty means not published.
    """

    class Kind(models.TextChoices):
        PRIVACY = "PRIVACY"
        REFUND = "REFUND"
        TERMS = "TERMS"
        SHIPPING = "SHIPPING"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="policies",
    )

    kind = models.CharField(max_length=10, choices=Kind.choices)

    content = models.TextField(blank=True, validators=[MaxLengthValidator(50000)])

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "store_policies"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "kind"],
                name="store_policies_client_id_kind_unique",
            ),
        ]
