from django.db import transaction
from rest_framework.exceptions import ValidationError

from catalog.models import Product
from catalog.product_services import save_checked
from catalog.services import lock_store

from .models import StorefrontSettings
from .services import BESTSELLER_COUNT


class BestsellerService:
    """What the admin chooses for the Bestsellers section: whether it shows, where, and the picked products."""

    @classmethod
    def current(cls, client):
        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        picks = (
            Product.objects.filter(client=client, bestseller_position__isnull=False)
            .prefetch_related("images")
            .order_by("bestseller_position", "id")
        )

        return settings, list(picks)

    @classmethod
    @transaction.atomic
    def save(cls, client, data):
        lock_store(client)
        ids = data["product_ids"]

        if len(ids) > BESTSELLER_COUNT:
            raise ValidationError({"product_ids": [f"Pick at most {BESTSELLER_COUNT} products."]})

        products = {
            p.id: p
            for p in Product.objects.filter(client=client, id__in=ids, status=Product.Status.ACTIVE)
        }

        if len(products) != len(set(ids)):
            raise ValidationError({"product_ids": ["Only active products of this store can be picked."]})

        Product.objects.filter(client=client, bestseller_position__isnull=False).update(bestseller_position=None)

        for position, product_id in enumerate(ids):
            product = products[product_id]
            product.bestseller_position = position
            save_checked(product)

        settings, _ = StorefrontSettings.objects.get_or_create(client=client)
        settings.bestsellers_enabled = data["enabled"]
        settings.bestsellers_placement = data["placement"]

        if "title" in data:
            settings.bestsellers_title = " ".join(data["title"].split())

        save_checked(settings)

        return cls.current(client)
