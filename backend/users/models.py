from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from clients.models import Client

from .validators import phone_validator, pincode_validator


class User(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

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


class Address(models.Model):
    """A delivery address a customer has saved for reuse at checkout."""

    client = models.ForeignKey(
        Client,
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="addresses",
    )

    user = models.ForeignKey(
        User,
        db_column="user_id",
        on_delete=models.CASCADE,
        related_name="addresses",
    )

    name = models.CharField(max_length=300)

    phone = models.CharField(max_length=16, validators=[phone_validator])

    line1 = models.CharField(max_length=255)

    line2 = models.CharField(max_length=255, blank=True)

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    pincode = models.CharField(max_length=6, validators=[pincode_validator])

    # At most one per customer; the first address saved becomes it.
    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_addresses"

        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_default=True),
                name="user_addresses_one_default_per_user",
            ),
        ]

    def clean(self):

        if self.user_id and self.user.client_id != self.client_id:
            raise ValidationError({"user": "Customer belongs to another store."})

    def __str__(self):
        return f"{self.name}, {self.city} {self.pincode}"
