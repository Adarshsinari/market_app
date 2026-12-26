import re

from django.conf import settings
from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.db.models import Count, Q
from rest_framework.exceptions import NotFound, ValidationError

from catalog.models import Product
from orders.models import Order
from store_admins.models import StoreAdmin
from user_authentication.models import OtpVerification, RefreshToken
from users.models import User

from .models import Client

DOMAIN = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$")


def clean_domain(value):
    """A bare host name: lower case, no scheme, port or path."""
    domain = (value or "").strip().lower()

    if not DOMAIN.match(domain):
        raise ValidationError(
            {"domain": "Enter a host name such as shop.example.com, without http:// or a port."}
        )

    return domain


def save_checked(instance, renames=None):
    try:
        # details defaults to {}, which full_clean treats as blank.
        instance.full_clean(exclude=["details"])
    except ModelValidationError as exc:
        errors = exc.message_dict
        for model_field, api_field in (renames or {}).items():
            if model_field in errors:
                errors[api_field] = errors.pop(model_field)
        raise ValidationError(errors)

    instance.save()


class ClientService:
    """Super user's view of the clients. Counts only; never a client's own rows."""

    @classmethod
    def queryset(cls, q=None, status=None):
        clients = Client.objects.order_by("id")

        if status:
            clients = clients.filter(status=status)

        if q:
            clients = clients.filter(
                Q(name__icontains=q) | Q(email__icontains=q) | Q(domain__icontains=q)
            )

        return clients

    @classmethod
    def counts(cls, client_ids):
        """Totals per client, one grouped query for each table."""

        def grouped(model):
            rows = (
                model.objects.filter(client_id__in=client_ids)
                .values("client_id")
                .annotate(total=Count("id"))
            )
            return {row["client_id"]: row["total"] for row in rows}

        tables = {
            "products": grouped(Product),
            "orders": grouped(Order),
            "customers": grouped(User),
        }

        return {
            client_id: {name: table.get(client_id, 0) for name, table in tables.items()}
            for client_id in client_ids
        }

    @classmethod
    def admins(cls, client_ids):
        rows = StoreAdmin.objects.filter(
            client_id__in=client_ids, role=StoreAdmin.Role.ADMIN
        )
        return {admin.client_id: admin for admin in rows}

    @classmethod
    def get(cls, client_id):
        client = Client.objects.filter(id=client_id).first()

        if not client:
            raise NotFound("Client not found.")

        return client

    @classmethod
    def create(cls, name, email, domain, admin_name, admin_email):
        domain = clean_domain(domain)

        with transaction.atomic():
            client = Client(
                name=name, email=email.strip().lower(), domain=domain,
                status=Client.Status.ACTIVE,
            )
            save_checked(client)

            admin = StoreAdmin(
                client=client,
                name=admin_name,
                # Login looks emails up in lower case.
                email=admin_email.strip().lower(),
                role=StoreAdmin.Role.ADMIN,
                status=StoreAdmin.Status.ACTIVE,
            )
            try:
                admin.full_clean(exclude=["details"])
            except ModelValidationError as exc:
                errors = exc.message_dict
                for field in ("name", "email"):
                    if field in errors:
                        errors[f"admin_{field}"] = errors.pop(field)
                raise ValidationError(errors)
            admin.save()

        return client

    @classmethod
    def update(cls, client_id, data):
        with transaction.atomic():
            client = Client.objects.select_for_update().filter(id=client_id).first()

            if not client:
                raise NotFound("Client not found.")

            if "name" in data:
                client.name = data["name"]
            if "email" in data:
                client.email = data["email"].strip().lower()
            if "domain" in data:
                client.domain = clean_domain(data["domain"])

            save_checked(client)

        return client

    @classmethod
    def set_status(cls, client_id, status):
        """Deactivating takes the client's store and admin login offline; nothing is deleted."""

        if status == Client.Status.INACTIVE and client_id == settings.PLATFORM_CLIENT_ID:
            raise ValidationError(
                {"detail": "The platform client hosts the super user and cannot be deactivated."}
            )

        with transaction.atomic():
            client = Client.objects.select_for_update().filter(id=client_id).first()

            if not client:
                raise NotFound("Client not found.")

            client.status = status
            save_checked(client)

        return client


class ClientAdminService:
    """The super user's tools for a client's one admin: rename, change email, switch off."""

    @classmethod
    def update(cls, client_id, data):
        with transaction.atomic():
            admin = (
                StoreAdmin.objects.select_for_update()
                .filter(client_id=client_id, role=StoreAdmin.Role.ADMIN)
                .first()
            )

            if not admin:
                raise NotFound("This client has no admin.")

            previous = (admin.email, admin.status)

            if "name" in data:
                admin.name = data["name"].strip()
            if "email" in data:
                # Login looks emails up in lower case.
                admin.email = data["email"].strip().lower()
            if "status" in data:
                admin.status = data["status"]

            try:
                admin.full_clean(exclude=["details"])
            except ModelValidationError as exc:
                raise ValidationError(exc.message_dict)

            admin.save()

            # A new email or a switched-off admin must not stay signed in or keep a pending code.
            if (admin.email, admin.status) != previous:
                RefreshToken.objects.filter(store_admin=admin, revoked=False).update(revoked=True)
                OtpVerification.objects.filter(store_admin=admin).delete()

        return admin
