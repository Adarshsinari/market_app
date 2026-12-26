from django.db.models import Exists, Min, OuterRef, Prefetch, Q
from rest_framework.exceptions import NotFound

from .models import Category, Product, ProductImage, ProductVariant


class StorefrontService:
    """
    What customers may see in one store.

    A category is visible when it and every category above it are ACTIVE. A
    product is visible when it is ACTIVE, sits in a visible category and has
    at least one ACTIVE variant. Inactive variants and images are hidden.
    """

    @staticmethod
    def category_tree(client):
        """Visible categories as [{"category": ..., "children": [...]}]."""

        children = {}

        for category in (
            Category.objects
            .filter(client=client, status=Category.Status.ACTIVE)
            .order_by("sort_order", "name", "id")
        ):
            children.setdefault(category.parent_id, []).append(category)

        # Walking down from the top level leaves out anything under an inactive parent.
        def build(parent_id):
            return [
                {"category": category, "children": build(category.id)}
                for category in children.get(parent_id, [])
            ]

        return build(None)

    @staticmethod
    def _walk(tree):
        for node in tree:
            yield node
            yield from StorefrontService._walk(node["children"])

    @classmethod
    def visible_category_ids(cls, client):

        return {node["category"].id for node in cls._walk(cls.category_tree(client))}

    @classmethod
    def category_path(cls, tree, category_id):
        """The categories from the top level down to this one."""

        nodes = {node["category"].id: node["category"] for node in cls._walk(tree)}
        path = []
        category = nodes.get(category_id)

        while category:
            path.insert(0, category)
            category = nodes.get(category.parent_id)

        return path

    @classmethod
    def products(
        cls, client, category_slug=None, q=None, ordering="newest",
        min_price=None, max_price=None, in_stock=False,
    ):

        tree = cls.category_tree(client)

        if category_slug:
            node = next(
                (n for n in cls._walk(tree) if n["category"].slug == category_slug),
                None,
            )

            if not node:
                raise NotFound("Category not found.")

            # A category page includes the products of its subcategories.
            category_ids = [n["category"].id for n in cls._walk([node])]

        else:
            category_ids = [n["category"].id for n in cls._walk(tree)]

        active_variants = ProductVariant.objects.filter(
            product=OuterRef("pk"), status=ProductVariant.Status.ACTIVE
        )

        products = (
            Product.objects
            .filter(
                client=client,
                status=Product.Status.ACTIVE,
                category_id__in=category_ids,
            )
            .annotate(
                price_from=Min(
                    "variants__price",
                    filter=Q(variants__status=ProductVariant.Status.ACTIVE),
                ),
                in_stock=Exists(active_variants.filter(stock_quantity__gt=0)),
            )
            .filter(price_from__isnull=False)
            .prefetch_related(cls._images())
        )

        if q:
            products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))

        # Prices compare with the product's starting price, the one the cards show.
        if min_price is not None:
            products = products.filter(price_from__gte=min_price)

        if max_price is not None:
            products = products.filter(price_from__lte=max_price)

        if in_stock:
            products = products.filter(in_stock=True)

        order = {
            "newest": ("-id",),
            "price_asc": ("price_from", "id"),
            "price_desc": ("-price_from", "id"),
            "name": ("name", "id"),
        }[ordering]

        return products.order_by(*order)

    @classmethod
    def product(cls, client, slug):
        """One visible product, with its category path. Returns (product, path)."""

        product = (
            cls.products(client)
            .filter(slug=slug)
            .prefetch_related(
                Prefetch(
                    "variants",
                    queryset=ProductVariant.objects
                    .filter(status=ProductVariant.Status.ACTIVE)
                    .order_by("id"),
                )
            )
            .first()
        )

        if not product:
            raise NotFound("Product not found.")

        path = cls.category_path(cls.category_tree(client), product.category_id)

        return product, path

    @staticmethod
    def _images():
        return Prefetch(
            "images",
            queryset=ProductImage.objects
            .filter(status=ProductImage.Status.ACTIVE)
            .order_by("sort_order", "id"),
        )

    @staticmethod
    def variant_images():
        """Prefetch for variants loaded with select_related("product")."""
        return Prefetch(
            "product__images",
            queryset=ProductImage.objects
            .filter(status=ProductImage.Status.ACTIVE)
            .order_by("sort_order", "id"),
        )

    @staticmethod
    def variant_image(variant):
        """The variant's own picture, else the product's first. Needs variant_images()."""
        images = list(variant.product.images.all())
        own = next((image for image in images if image.variant_id == variant.id), None)

        return own or (images[0] if images else None)
