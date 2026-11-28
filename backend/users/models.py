from django.db import models
from django.db.models import Q
from clients.models import Client


class User(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active"
        INACTIVE = "inactive"

    client = models.ForeignKey(
        Client,
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="users"
    )

    name = models.CharField(
        max_length=300,
        null=True,
        blank=True,
    )

    email = models.EmailField(
        max_length=255,
        null=True,
        blank=True,
    )

    phone_number = models.CharField(
        max_length=18,
        null=True,
        blank=True,
    )

    details = models.JSONField(default=dict)

    status = models.CharField(max_length=10, choices=Status.choices)

    last_login_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    # DRF's IsAuthenticated permission reads this.
    @property
    def is_authenticated(self):
        return True

    class Meta:
        db_table = "users"

        constraints = [
            models.UniqueConstraint(
                fields=["client", "email"],
                name="users_client_id_email_unique",
            ),
            models.UniqueConstraint(
                fields=["client", "phone_number"],
                name="users_client_id_phone_unique",
            ),
            models.CheckConstraint(
                condition=(
                    Q(email__isnull=False)
                    | Q(phone_number__isnull=False)
                ),
                name="users_email_or_phone_required",
            ),
        ]

    def __str__(self):
        return self.name or self.email or self.phone_number or str(self.id)