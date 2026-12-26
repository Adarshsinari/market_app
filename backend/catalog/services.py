from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.exceptions import NotFound, ValidationError

from clients.models import Client

from .models import Category


def lock_store(client):
    """
    Serialise writes to one store's catalog. no_key lets other rows that
    reference the store still be inserted.
    """
    Client.objects.select_for_update(no_key=True).get(id=client.id)


def slug_taken(model, client, slug, exclude_id=None):

    return (
        model.objects
        .filter(client=client, slug=slug)
        .exclude(id=exclude_id)
        .exists()
    )


def free_slug(model, client, name, fallback):
    """A slug made from the name, numbered if the store already uses it."""

    max_length = model._meta.get_field("slug").max_length
    # slugify drops non-Latin characters and can return nothing.
    base = slugify(name) or fallback
    slug = base[:max_length]
    number = 1

    while slug_taken(model, client, slug):
        number += 1
        suffix = f"-{number}"
        slug = base[:max_length - len(suffix)] + suffix

    return slug


class CategoryService:
    """
    Reads and writes one store's categories.

    Every write locks the store's row first. Otherwise two requests could each
    pass the checks and together create a loop, a fourth level or a duplicate slug.
    """

    @staticmethod
    def get(client, category_id):

        category = Category.objects.filter(client=client, id=category_id).first()

        if not category:
            raise NotFound("Category not found.")

        return category

    @staticmethod
    def tree(client):
        """The store's categories grouped by parent id (None is the top level)."""

        categories = list(
            Category.objects
            .filter(client=client)
            .order_by("sort_order", "name", "id")
        )
        children = {}

        for category in categories:
            children.setdefault(category.parent_id, []).append(category)

        return children

    @classmethod
    @transaction.atomic
    def create(cls, client, data):

        cls._lock_store(client)

        category = Category(client=client)

        if "slug" not in data:
            data = {**data, "slug": cls._free_slug(client, data["name"])}

        return cls._save(category, data)

    @classmethod
    @transaction.atomic
    def update(cls, client, category_id, data):

        cls._lock_store(client)

        return cls._save(cls.get(client, category_id), data)

    @classmethod
    @transaction.atomic
    def delete(cls, client, category_id):
        """
        Soft delete: the row is kept and marked INACTIVE, along with its
        subcategories so an inactive category never has active children.
        """

        cls._lock_store(client)

        category = cls.get(client, category_id)
        ids = [category.id]
        level = [category.id]

        while level:
            level = list(
                Category.objects
                .filter(client=client, parent_id__in=level)
                .values_list("id", flat=True)
            )
            ids.extend(level)

        Category.objects.filter(client=client, id__in=ids).update(
            status=Category.Status.INACTIVE,
            updated_at=timezone.now(),
        )

        category.refresh_from_db()

        return category

    @staticmethod
    def _lock_store(client):
        lock_store(client)

    @classmethod
    def _save(cls, category, data):

        data = dict(data)

        if "parent_id" in data:
            parent_id = data.pop("parent_id")
            category.parent = None

            if parent_id is not None:
                category.parent = Category.objects.filter(
                    client=category.client_id, id=parent_id
                ).first()

                if not category.parent:
                    raise ValidationError({"parent_id": ["Parent category not found."]})

        if "slug" in data and cls._slug_taken(
            category.client_id, data["slug"], exclude_id=category.id
        ):
            raise ValidationError({"slug": ["Slug is already in use."]})

        for field, value in data.items():
            setattr(category, field, value)

        try:
            # Runs Category.clean(), which checks loops and depth.
            category.full_clean()

        except ModelValidationError as exc:
            errors = exc.message_dict

            if "parent" in errors:
                errors["parent_id"] = errors.pop("parent")

            raise ValidationError(errors)

        category.save()

        return category

    @staticmethod
    def _slug_taken(client, slug, exclude_id=None):
        return slug_taken(Category, client, slug, exclude_id)

    @staticmethod
    def _free_slug(client, name):
        return free_slug(Category, client, name, "category")
