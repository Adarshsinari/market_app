from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, Value
from clients.models import Client


class StoreAdmin(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    class Role(models.TextChoices):
        # One per system: manages the clients, sees no store data.
        SUPER_USER = "SUPER_USER"
        # One per client: manages that client's own store.
        ADMIN = "ADMIN"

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
            ),
            models.UniqueConstraint(
                fields=["client"],
                condition=Q(role="ADMIN"),
                name="store_admins_one_admin_per_client",
            ),
            models.UniqueConstraint(
                Value(1),
                condition=Q(role="SUPER_USER"),
                name="store_admins_one_super_user",
            ),
        ]

    def clean(self):
        others = StoreAdmin.objects.exclude(pk=self.pk)

        if self.role == self.Role.ADMIN and others.filter(
            client_id=self.client_id, role=self.Role.ADMIN
        ).exists():
            raise ValidationError("This client already has an admin.")

        if self.role == self.Role.SUPER_USER and others.filter(
            role=self.Role.SUPER_USER
        ).exists():
            raise ValidationError("A super user already exists.")

    def __str__(self):
        return self.name or self.email or str(self.id)