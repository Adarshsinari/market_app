from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.db.models import Prefetch, Q
from rest_framework.exceptions import NotFound, ValidationError

from .models import Category, Product, ProductImage, ProductVariant
from .services import free_slug, lock_store, slug_taken


def save_checked(instance, renames=None):
    """
    Run the model's clean() and field checks, then save. Model errors become
    API errors, with field names changed as in `renames` (e.g. category to
    category_id).
    """

    try:
        instance.full_clean()

    except ModelValidationError as exc:
        errors = exc.message_dict

        for model_field, api_field in (renames or {}).items():
            if model_field in errors:
                errors[api_field] = errors.pop(model_field)

        raise ValidationError(errors)

    instance.save()

    return instance


class ProductService:
    """
    Reads and writes one store's products.

    Like categories, every write locks the store's row first so concurrent
    requests cannot duplicate a slug or leave an active product without a
    sellable variant. Products are never deleted, only archived.
    """

    @staticmethod
    def queryset(client):

        return Product.objects.filter(client=client).prefetch_related(
            Prefetch("variants", queryset=ProductVariant.objects.order_by("id")),
            Prefetch(
                "images",
                queryset=ProductImage.objects
                .filter(status=ProductImage.Status.ACTIVE)
                .order_by("sort_order", "id"),
            ),
        )

    @classmethod
    def get(cls, client, product_id):

        product = cls.queryset(client).filter(id=product_id).first()

        if not product:
            raise NotFound("Product not found.")

        return product

    @classmethod
    def list(cls, client, status=None, category_id=None, q=None):

        products = cls.queryset(client).order_by("-id")

        if status:
            products = products.filter(status=status)

        if category_id:
            products = products.filter(category_id=category_id)

        if q:
            products = products.filter(Q(name__icontains=q) | Q(slug__icontains=q))

        return products

    @classmethod
    @transaction.atomic
    def create(cls, client, data, variants):

        lock_store(client)

        data = dict(data)

        if "slug" not in data:
            data["slug"] = free_slug(Product, client, data["name"], "product")

        product = cls._save(Product(client=client), data)

        for index, variant_data in enumerate(variants):
            try:
                VariantService.save(
                    ProductVariant(client=client, product=product), variant_data
                )

            except ValidationError as exc:
                raise ValidationError({"variants": {str(index): exc.detail}})

        cls.require_sellable(product)

        return cls.get(client, product.id)

    @classmethod
    @transaction.atomic
    def update(cls, client, product_id, data):

        lock_store(client)

        product = cls.get(client, product_id)

        cls._save(product, data)
        cls.require_sellable(product)

        return cls.get(client, product.id)

    @classmethod
    @transaction.atomic
    def delete(cls, client, product_id):
        """Soft delete: the product is kept and marked ARCHIVED."""

        lock_store(client)

        product = cls.get(client, product_id)

        cls._save(product, {"status": Product.Status.ARCHIVED})

        return cls.get(client, product.id)

    @staticmethod
    def require_sellable(product):
        """An active product needs at least one active variant."""

        if (
            product.status == Product.Status.ACTIVE
            and not product.variants.filter(status=ProductVariant.Status.ACTIVE).exists()
        ):
            raise ValidationError(
                {"status": ["An active product needs at least one active variant."]}
            )

    @staticmethod
    def _save(product, data):

        data = dict(data)

        if "category_id" in data:
            category = Category.objects.filter(
                client=product.client_id, id=data.pop("category_id")
            ).first()

            if not category:
                raise ValidationError({"category_id": ["Category not found."]})

            if (
                category.status != Category.Status.ACTIVE
                and category.id != product.category_id
            ):
                raise ValidationError({"category_id": ["Category is not active."]})

            product.category = category

        if "slug" in data and slug_taken(
            Product, product.client_id, data["slug"], exclude_id=product.id
        ):
            raise ValidationError({"slug": ["Slug is already in use."]})

        for field, value in data.items():
            setattr(product, field, value)

        return save_checked(product, renames={"category": "category_id"})


class VariantService:
    """Reads and writes the variants of one store's products."""

    @classmethod
    def get(cls, client, product_id, variant_id):

        variant = (
            ProductVariant.objects
            .select_related("product")
            .filter(client=client, product_id=product_id, id=variant_id)
            .first()
        )

        if not variant:
            raise NotFound("Variant not found.")

        return variant

    @classmethod
    @transaction.atomic
    def create(cls, client, product_id, data):

        lock_store(client)

        product = ProductService.get(client, product_id)

        variant = cls.save(ProductVariant(client=client, product=product), data)

        ProductService.require_sellable(product)

        return variant

    @classmethod
    @transaction.atomic
    def update(cls, client, product_id, variant_id, data):

        lock_store(client)

        variant = cls.get(client, product_id, variant_id)

        cls.save(variant, data)

        ProductService.require_sellable(variant.product)

        return variant

    @classmethod
    @transaction.atomic
    def delete(cls, client, product_id, variant_id):
        """Soft delete: the variant is kept and marked INACTIVE."""

        lock_store(client)

        variant = cls.get(client, product_id, variant_id)

        cls.save(variant, {"status": ProductVariant.Status.INACTIVE})

        ProductService.require_sellable(variant.product)

        return variant

    @staticmethod
    def save(variant, data):

        data = dict(data)

        for field, value in data.items():
            setattr(variant, field, value)

        if "sku" in data and (
            ProductVariant.objects
            .filter(client=variant.client_id, sku=variant.sku)
            .exclude(id=variant.id)
            .exists()
        ):
            raise ValidationError({"sku": ["SKU is already in use."]})

        if ("options" in data or variant.id is None) and (
            ProductVariant.objects
            .filter(product=variant.product_id, options=variant.options)
            .exclude(id=variant.id)
            .exists()
        ):
            raise ValidationError(
                {"options": ["A variant with these options already exists."]}
            )

        return save_checked(variant)
