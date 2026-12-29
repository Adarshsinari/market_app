from django.db import transaction
from rest_framework.exceptions import ValidationError

from catalog.models import Category, Product
from catalog.product_services import save_checked
from catalog.services import lock_store

from .models import StorefrontSettings
from .services import CATEGORY_TILE_COUNT, CUSTOM_COUNT


def clean_title(value):
    return " ".join((value or "").split())


class CategoriesRowService:
    """The Categories row on the home page: whether it shows, where, its title and which categories (if picked)."""

    @classmethod
    def current(cls, client):
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        picks = Category.objects.filter(client=client, tile_position__isnull=False).order_by("tile_position", "id")

        return settings, list(picks)

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        ids = data["category_ids"]

        if len(ids) > CATEGORY_TILE_COUNT:
            raise ValidationError({"category_ids": [f"Pick at most {CATEGORY_TILE_COUNT} categories."]})

        categories = {c.id: c for c in Category.objects.filter(client=client, id__in=ids, status=Category.Status.ACTIVE)}

        if len(categories) != len(set(ids)):
            raise ValidationError({"category_ids": ["Only active categories of this store can be picked."]})

        Category.objects.filter(client=client, tile_position__isnull=False).update(tile_position=None)

        for position, category_id in enumerate(ids):
            category = categories[category_id]
            category.tile_position = position
            save_checked(category)

        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        settings.categories_enabled = data["enabled"]
        settings.categories_placement = data["placement"]
        settings.categories_title = clean_title(data["title"])
        save_checked(settings)

        return settings, [categories[category_id] for category_id in ids]


class LatestService:
    """The Latest row: whether it shows, where, its title and how many of the newest products."""

    @classmethod
    def current(cls, client):
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)

        return settings

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        settings.latest_enabled = data["enabled"]
        settings.latest_placement = data["placement"]
        settings.latest_title = clean_title(data["title"])
        settings.latest_count = data["count"]

        return save_checked(settings)


class CustomSectionService:
    """The Custom row: a title and products the admin picks by hand."""

    @classmethod
    def current(cls, client):
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        picks = (
            Product.objects.filter(client=client, custom_position__isnull=False)
            .prefetch_related("images")
            .order_by("custom_position", "id")
        )

        return settings, list(picks)

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        ids = data["product_ids"]

        if len(ids) > CUSTOM_COUNT:
            raise ValidationError({"product_ids": [f"Pick at most {CUSTOM_COUNT} products."]})

        products = {
            p.id: p
            for p in Product.objects.filter(client=client, id__in=ids, status=Product.Status.ACTIVE)
        }

        if len(products) != len(set(ids)):
            raise ValidationError({"product_ids": ["Only active products of this store can be picked."]})

        Product.objects.filter(client=client, custom_position__isnull=False).update(custom_position=None)

        for position, product_id in enumerate(ids):
            product = products[product_id]
            product.custom_position = position
            save_checked(product)

        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        settings.custom_enabled = data["enabled"]
        settings.custom_placement = data["placement"]
        settings.custom_title = clean_title(data["title"])
        save_checked(settings)

        return cls.current(client)
