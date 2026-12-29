from django.db.models import Avg, Count, Exists, F, FloatField, IntegerField, Min, OuterRef, Prefetch, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from rest_framework.exceptions import NotFound

from catalog.models import Category, Product, ProductImage, ProductVariant
from reviews.models import ProductReview

from .models import StorefrontSettings


BESTSELLER_COUNT = 8
BESTSELLER_MIN_SHOWN = 4
CUSTOM_COUNT = 8
CATEGORY_TILE_COUNT = 12  # most categories the admin can pick for the home page Categories row

# Row titles used when the admin has not written their own.
DEFAULT_TITLES = {"categories": "Categories", "bestsellers": "Bestsellers", "latest": "Latest", "custom": "Featured"}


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

    @staticmethod
    def settings(client):
        """The store's home page settings. Read only: with no row yet, an unsaved one holds the defaults."""

        return StorefrontSettings.objects.filter(client=client).first() or StorefrontSettings(client=client)

    @classmethod
    def category_tiles(cls, client, settings):
        """
        The categories for the home page Categories row, as category objects. The admin's visible picks in
        their order; with no visible pick, every visible top level category. Empty when the row is off.
        """

        if not settings.categories_enabled:
            return []

        tree = cls.category_tree(client)
        picked = sorted(
            (n["category"] for n in cls._walk(tree) if n["category"].tile_position is not None),
            key=lambda category: (category.tile_position, category.id),
        )

        return picked[:CATEGORY_TILE_COUNT] or [node["category"] for node in tree]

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
        min_price=None, max_price=None, in_stock=False, category_ids=None,
    ):

        tree = cls.category_tree(client) if category_ids is None else []

        if category_ids is not None:
            # The caller already worked out which categories to look in.
            pass

        elif category_slug:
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

        # Public reviews only. Subqueries, so they do not multiply with the variants join below.
        reviews = ProductReview.objects.filter(
            product=OuterRef("pk"), status=ProductReview.Status.ACTIVE
        ).order_by().values("product")

        products = (
            Product.objects
            .filter(
                client=client,
                status=Product.Status.ACTIVE,
                category_id__in=category_ids,
            )
            .annotate(
                rating_avg=Subquery(reviews.annotate(a=Avg("rating")).values("a"), output_field=FloatField()),
                rating_count=Coalesce(
                    Subquery(reviews.annotate(n=Count("id")).values("n"), output_field=IntegerField()), 0
                ),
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
            # Best rated first. Products with no reviews come last.
            "rating": (F("rating_avg").desc(nulls_last=True), "-rating_count", "-id"),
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

    @classmethod
    def bestsellers(cls, client):
        """
        (settings, products). The admin's picks come first, in their order; any
        room left is filled with the products that sold the most units
        (cancelled orders do not count). Only visible products are shown.
        """
        from orders.models import Order, OrderItem

        settings = cls.settings(client)

        if not settings.bestsellers_enabled:
            return settings, []

        picked = list(
            cls.products(client)
            .filter(bestseller_position__isnull=False)
            .order_by("bestseller_position", "id")[:BESTSELLER_COUNT]
        )

        # Fewer than 4 picks are topped up to 4; 4 or more are shown as chosen.
        room = BESTSELLER_MIN_SHOWN - len(picked)

        if room > 0:
            ranking = list(
                OrderItem.objects.filter(client=client, variant__isnull=False)
                .exclude(order__status=Order.Status.CANCELLED)
                .exclude(variant__product_id__in=[p.id for p in picked])
                .values("variant__product_id")
                .annotate(sold=Sum("quantity"))
                .order_by("-sold", "variant__product_id")
                .values_list("variant__product_id", flat=True)[: room * 3]
            )
            found = {p.id: p for p in cls.products(client).filter(id__in=ranking)}
            picked += [found[pid] for pid in ranking if pid in found][:room]

        return settings, picked

    @classmethod
    def latest(cls, client):
        """(settings, products): the newest visible products, as many as the admin chose."""
        settings = cls.settings(client)

        if not settings.latest_enabled:
            return settings, []

        return settings, list(cls.products(client, ordering="newest")[: settings.latest_count])

    @classmethod
    def custom(cls, client):
        """(settings, products): the admin's hand-picked products that are visible, in their order."""
        settings = cls.settings(client)

        if not settings.custom_enabled:
            return settings, []

        picked = (
            cls.products(client)
            .filter(custom_position__isnull=False)
            .order_by("custom_position", "id")[:CUSTOM_COUNT]
        )

        return settings, list(picked)

    @classmethod
    def similar(cls, client, product, limit=4):
        """
        Other visible products a shopper may like: first from the same category,
        then from the category above it (with its subcategories), and so on up
        the tree. In stock and well rated come first within each step.
        """
        tree = cls.category_tree(client)
        nodes = {n["category"].id: n for n in cls._walk(tree)}
        path = cls.category_path(tree, product.category_id)

        chosen = []
        seen = {product.id}

        for category in reversed(path):
            if len(chosen) >= limit:
                break

            ids = [n["category"].id for n in cls._walk([nodes[category.id]])]
            found = (
                cls.products(client, category_ids=ids)
                .exclude(id__in=seen)
                .order_by(
                    "-in_stock",
                    F("rating_avg").desc(nulls_last=True),
                    "-rating_count",
                    "-id",
                )[: limit - len(chosen)]
            )

            for item in found:
                chosen.append(item)
                seen.add(item.id)

        return chosen
