from django.db import transaction
from django.db.models import Max
from rest_framework.exceptions import NotFound, ValidationError

from catalog.product_services import save_checked
from catalog.services import lock_store

from .models import Banner


MAX_ACTIVE_BANNERS = 10


class BannerService:
    """
    The slides of one store's home page. Removing one only hides it
    (INACTIVE); it can be shown again.
    """

    @classmethod
    def queryset(cls, client):
        return Banner.objects.filter(client=client).order_by("sort_order", "id")

    @classmethod
    def active(cls, client):
        return cls.queryset(client).filter(status=Banner.Status.ACTIVE)

    @classmethod
    def get(cls, client, banner_id):
        banner = cls.queryset(client).filter(id=banner_id).first()

        if not banner:
            raise NotFound("Banner not found.")

        return banner

    @classmethod
    def _check_limit(cls, client, exclude_id=None):
        active = cls.active(client)

        if exclude_id:
            active = active.exclude(id=exclude_id)

        if active.count() >= MAX_ACTIVE_BANNERS:
            raise ValidationError(
                {"status": [f"A store can show at most {MAX_ACTIVE_BANNERS} banners. Hide one first."]}
            )

    @classmethod
    @transaction.atomic
    def create(cls, client, data):
        lock_store(client)
        data = dict(data)

        if data.get("status", Banner.Status.ACTIVE) == Banner.Status.ACTIVE:
            cls._check_limit(client)

        if "sort_order" not in data:
            last = cls.queryset(client).aggregate(last=Max("sort_order"))["last"]
            data["sort_order"] = 0 if last is None else last + 1

        return cls._save(Banner(client=client), data)

    @classmethod
    @transaction.atomic
    def update(cls, client, banner_id, data):
        lock_store(client)
        banner = cls.get(client, banner_id)

        if data.get("status") == Banner.Status.ACTIVE and banner.status != Banner.Status.ACTIVE:
            cls._check_limit(client, exclude_id=banner.id)

        return cls._save(banner, data)

    @classmethod
    @transaction.atomic
    def delete(cls, client, banner_id):
        """Soft delete: the banner is hidden, not removed."""
        lock_store(client)

        return cls._save(cls.get(client, banner_id), {"status": Banner.Status.INACTIVE})

    @staticmethod
    def _save(banner, data):
        for field, value in data.items():
            setattr(banner, field, value.strip() if isinstance(value, str) else value)

        return save_checked(banner)
