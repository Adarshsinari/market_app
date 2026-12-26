from django.db import transaction
from django.db.models import Max
from rest_framework.exceptions import NotFound, ValidationError

from .models import ProductImage, ProductVariant
from .product_services import ProductService, save_checked
from .services import lock_store

MAX_IMAGES_PER_PRODUCT = 10


class ImageService:
    """
    Reads and writes the images of one store's products.

    Removing an image only marks it INACTIVE: the row and the file are kept.
    Inactive images are hidden everywhere in the API.
    """

    @classmethod
    def get(cls, client, product_id, image_id):

        image = (
            ProductImage.objects
            .select_related("product")
            .filter(
                client=client,
                product_id=product_id,
                id=image_id,
                status=ProductImage.Status.ACTIVE,
            )
            .first()
        )

        if not image:
            raise NotFound("Image not found.")

        return image

    @classmethod
    @transaction.atomic
    def create(cls, client, product_id, data):

        lock_store(client)

        product = ProductService.get(client, product_id)
        data = dict(data)

        active = ProductImage.objects.filter(
            product=product, status=ProductImage.Status.ACTIVE
        )

        if active.count() >= MAX_IMAGES_PER_PRODUCT:
            raise ValidationError(
                {"image": [f"A product can have at most {MAX_IMAGES_PER_PRODUCT} images."]}
            )

        if "sort_order" not in data:
            last = active.aggregate(last=Max("sort_order"))["last"]
            data["sort_order"] = 0 if last is None else last + 1

        image = ProductImage(client=client, product=product)

        return cls._save(image, data)

    @classmethod
    @transaction.atomic
    def update(cls, client, product_id, image_id, data):

        lock_store(client)

        return cls._save(cls.get(client, product_id, image_id), data)

    @classmethod
    @transaction.atomic
    def delete(cls, client, product_id, image_id):
        """Soft delete: the image is kept and marked INACTIVE."""

        lock_store(client)

        return cls._save(
            cls.get(client, product_id, image_id),
            {"status": ProductImage.Status.INACTIVE},
        )

    @staticmethod
    def _save(image, data):

        data = dict(data)

        if "variant_id" in data:
            variant_id = data.pop("variant_id")
            image.variant = None

            if variant_id is not None:
                image.variant = ProductVariant.objects.filter(
                    client=image.client_id, product=image.product_id, id=variant_id
                ).first()

                if not image.variant:
                    raise ValidationError({"variant_id": ["Variant not found."]})

        for field, value in data.items():
            setattr(image, field, value)

        return save_checked(image, renames={"variant": "variant_id"})
