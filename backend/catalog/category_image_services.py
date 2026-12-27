from django.db import transaction

from .product_services import save_checked
from .services import CategoryService, lock_store


class CategoryImageService:
    """The optional picture of a category. Removing it clears the field and keeps the file."""

    @classmethod
    @transaction.atomic
    def set(cls, client, category_id, image):
        lock_store(client)
        category = CategoryService.get(client, category_id)
        category.image = image if image is not None else ""

        return save_checked(category)
