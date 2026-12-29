from django.db import transaction
from rest_framework.exceptions import NotFound

from catalog.product_services import save_checked

from .models import StorePolicy


# The URL name of each policy page and the title shown for it.
POLICIES = {
    "privacy-policy": (StorePolicy.Kind.PRIVACY, "Privacy policy"),
    "refund-policy": (StorePolicy.Kind.REFUND, "Refund policy"),
    "terms-of-service": (StorePolicy.Kind.TERMS, "Terms of service"),
    "shipping-policy": (StorePolicy.Kind.SHIPPING, "Shipping policy"),
}


class PolicyService:

    @classmethod
    def kind(cls, slug):
        if slug not in POLICIES:
            raise NotFound("Policy not found.")

        return POLICIES[slug][0]

    @classmethod
    def get(cls, client, slug):
        """(title, policy or None) for one page."""
        kind = cls.kind(slug)

        return POLICIES[slug][1], StorePolicy.objects.filter(client=client, kind=kind).first()

    @classmethod
    def all(cls, client):
        """Every policy page of the store, in a fixed order, with its text if any."""
        saved = {p.kind: p for p in StorePolicy.objects.filter(client=client)}

        return [(slug, title, saved.get(kind)) for slug, (kind, title) in POLICIES.items()]

    @classmethod
    @transaction.atomic
    def save(cls, client, slug, content):
        kind = cls.kind(slug)

        # Locks the row when it exists; the unique constraint settles two first saves at once.
        policy = StorePolicy.objects.select_for_update().filter(client=client, kind=kind).first()
        policy = policy or StorePolicy(client=client, kind=kind)
        policy.content = content.strip()

        return POLICIES[slug][1], save_checked(policy)
