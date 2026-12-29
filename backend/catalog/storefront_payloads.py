"""
What the public home page shows, one function per part. The single endpoints and the combined
/api/store/home/ both use these, so they always agree. Read only: nothing here writes a row.
"""

from .banner_serializers import StoreBannerSerializer
from .banner_services import BannerService
from .storefront_serializers import StoreProductCardSerializer
from .storefront_services import DEFAULT_TITLES, StorefrontService


def banners(client):
    return StoreBannerSerializer(BannerService.active(client), many=True).data


def categories_section(client):
    settings = StorefrontService.settings(client)

    return {
        "enabled": settings.categories_enabled,
        "placement": settings.categories_placement,
        "title": settings.categories_title or DEFAULT_TITLES["categories"],
        "categories": [
            {"id": c.id, "name": c.name, "slug": c.slug, "image": c.image.url if c.image else None}
            for c in StorefrontService.category_tiles(client, settings)
        ],
    }


def bestsellers(client):
    settings, products = StorefrontService.bestsellers(client)

    return {
        "enabled": settings.bestsellers_enabled,
        "placement": settings.bestsellers_placement,
        "title": settings.bestsellers_title or DEFAULT_TITLES["bestsellers"],
        "products": StoreProductCardSerializer(products, many=True).data,
    }


def latest(client):
    settings, products = StorefrontService.latest(client)

    return {
        "enabled": settings.latest_enabled,
        "placement": settings.latest_placement,
        "title": settings.latest_title or DEFAULT_TITLES["latest"],
        "products": StoreProductCardSerializer(products, many=True).data,
    }


def custom(client):
    settings, products = StorefrontService.custom(client)

    return {
        "enabled": settings.custom_enabled,
        "placement": settings.custom_placement,
        "title": settings.custom_title or DEFAULT_TITLES["custom"],
        "products": StoreProductCardSerializer(products, many=True).data,
    }
