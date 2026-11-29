from django.db import models
from clients.models import Client


class StoreAdmin(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    class Role(models.TextChoices):
        OWNER = "OWNER"
        STAFF = "STAFF"

    client = models.ForeignKey(
        Client,
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="store_admins",
    )

    name = models.CharField(
        max_length=300,
    )

    email = models.EmailField(
        max_length=255,
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
    )

    details = models.JSONField(
        default=dict,
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.INACTIVE,
    )

    last_login_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    # DRF's IsAuthenticated permission reads this.
    @property
    def is_authenticated(self):
        return True

    class Meta:
        db_table = "store_admins"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "email"],
                name="store_admins_client_id_email_unique",
            )
        ]

    def __str__(self):
        return self.name or self.email or str(self.id)