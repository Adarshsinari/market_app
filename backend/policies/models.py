from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models


class StorePolicy(models.Model):
    """
    The text of one of a store's policy pages (privacy, refund, terms,
    shipping), written by the admin as plain text. Empty means not published.
    """

    class Kind(models.TextChoices):
        PRIVACY = "PRIVACY"
        REFUND = "REFUND"
        TERMS = "TERMS"
        SHIPPING = "SHIPPING"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="policies",
    )

    kind = models.CharField(max_length=10, choices=Kind.choices)

    content = models.TextField(blank=True, validators=[MaxLengthValidator(50000)])

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "store_policies"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "kind"],
                name="store_policies_client_id_kind_unique",
            ),
        ]
