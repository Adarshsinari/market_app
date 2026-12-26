from django.db.models import Prefetch

from catalog.models import Product, ProductImage, ProductVariant
from catalog.storefront_services import StorefrontService

from .services import MAX_QUANTITY


class CartService:
    """Shows the shopper the current state of the items in their cart."""

    @staticmethod
    def check(client, lines):
        """
        For each line, the current price, availability and the most that can
        be ordered. A line that cannot be bought comes back with
        available=False. Nothing is reserved here.
        """

        variants = {
            variant.id: variant
            for variant in ProductVariant.objects
            .select_related("product")
            .prefetch_related(
                Prefetch(
                    "product__images",
                    queryset=ProductImage.objects
                    .filter(status=ProductImage.Status.ACTIVE)
                    .order_by("sort_order", "id"),
                )
            )
            .filter(client=client, id__in=[line["variant_id"] for line in lines])
        }

        visible = StorefrontService.visible_category_ids(client)
        result = []

        for line in lines:
            variant = variants.get(line["variant_id"])

            sellable = (
                variant
                and variant.status == ProductVariant.Status.ACTIVE
                and variant.product.status == Product.Status.ACTIVE
                and variant.product.category_id in visible
            )

            if not sellable:
                result.append({"variant_id": line["variant_id"], "available": False})
                continue

            images = list(variant.product.images.all())
            own = next((image for image in images if image.variant_id == variant.id), None)
            image = own or (images[0] if images else None)

            result.append(
                {
                    "variant_id": variant.id,
                    "available": True,
                    "product_name": variant.product.name,
                    "product_slug": variant.product.slug,
                    "sku": variant.sku,
                    "options": variant.options,
                    "price": str(variant.price),
                    "compare_at_price": (
                        str(variant.compare_at_price) if variant.compare_at_price is not None else None
                    ),
                    "image": image.image.url if image else None,
                    "max_quantity": min(variant.stock_quantity, MAX_QUANTITY),
                }
            )

        return result
