from django.db import transaction
from rest_framework.exceptions import NotFound, ValidationError

from catalog.product_services import save_checked

from .models import Address, User

MAX_ADDRESSES = 10


class AddressService:
    """
    A customer's saved delivery addresses.

    Writes lock the customer's row first, so two requests cannot both become
    the default or push the customer past the limit. Orders keep their own
    copy of the address, so changing or removing one here never touches an
    order.
    """

    @staticmethod
    def list(user):

        return Address.objects.filter(client=user.client_id, user=user).order_by("-is_default", "-updated_at", "-id")

    @classmethod
    def get(cls, user, address_id):

        address = Address.objects.filter(client=user.client_id, user=user, id=address_id).first()

        if not address:
            raise NotFound("Address not found.")

        return address

    @classmethod
    @transaction.atomic
    def create(cls, user, data):

        cls._lock(user)

        existing = cls.list(user)

        if existing.count() >= MAX_ADDRESSES:
            raise ValidationError({"detail": [f"You can save at most {MAX_ADDRESSES} addresses."]})

        data = dict(data)
        # The first address is always the default.
        make_default = data.pop("is_default", False) or not existing.exists()

        if make_default:
            cls._clear_default(user)

        return save_checked(
            Address(client_id=user.client_id, user=user, is_default=make_default, **data)
        )

    @classmethod
    @transaction.atomic
    def update(cls, user, address_id, data):

        cls._lock(user)

        address = cls.get(user, address_id)
        data = dict(data)

        if "is_default" in data:
            make_default = data.pop("is_default")

            if make_default and not address.is_default:
                cls._clear_default(user)
                address.is_default = True
            elif not make_default and address.is_default:
                raise ValidationError(
                    {"is_default": ["Choose another address as the default instead."]}
                )

        for field, value in data.items():
            setattr(address, field, value)

        return save_checked(address)

    @classmethod
    @transaction.atomic
    def delete(cls, user, address_id):
        """Removes the address. If it was the default, the most recent one takes over."""

        cls._lock(user)

        address = cls.get(user, address_id)
        was_default = address.is_default
        address.delete()

        if was_default:
            replacement = cls.list(user).first()

            if replacement:
                replacement.is_default = True
                save_checked(replacement)

    @staticmethod
    def _lock(user):
        User.objects.select_for_update().get(id=user.id)

    @staticmethod
    def _clear_default(user):
        Address.objects.filter(user=user, is_default=True).update(is_default=False)
