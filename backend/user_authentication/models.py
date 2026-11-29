from django.db import models
from django.db.models import Q


def one_account_constraint(table):
    """A row belongs to a customer or to a store admin, never both."""

    return models.CheckConstraint(
        condition=(
            Q(user__isnull=False, store_admin__isnull=True)
            | Q(user__isnull=True, store_admin__isnull=False)
        ),
        name=f"{table}_one_account",
    )


class OtpVerification(models.Model):

    class Purpose(models.TextChoices):
        LOGIN = "LOGIN"

    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.CASCADE,
        db_column="client_id",
        related_name="otp_verifications",
    )

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="user_id",
    )

    store_admin = models.ForeignKey(
        "store_admins.StoreAdmin",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_column="store_admin_id",
        related_name="otp_verifications",
    )

    otp_hash = models.CharField(max_length=255)

    purpose = models.CharField(max_length=20, choices=Purpose.choices)

    expires_at = models.DateTimeField()

    used_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    attempts = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        db_table = "otp_verifications"
        constraints = [one_account_constraint("otp_verifications")]
        

class RefreshToken(models.Model):

    client = models.ForeignKey(
        "clients.Client",
        on_delete=models.CASCADE,
        db_column="client_id",
        null=True,
        blank=True,
        related_name="refresh_tokens",
    )

    user = models.ForeignKey(
        "users.User",
        on_delete=models.CASCADE,
        db_column="user_id",
        null=True,
        blank=True,
        related_name="refresh_tokens",
    )

    store_admin = models.ForeignKey(
        "store_admins.StoreAdmin",
        on_delete=models.CASCADE,
        db_column="store_admin_id",
        null=True,
        blank=True,
        related_name="refresh_tokens",
    )

    token_hash = models.CharField(max_length=255)

    last_used_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    expires_at = models.DateTimeField()

    revoked = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "refresh_tokens"
        constraints = [one_account_constraint("refresh_tokens")]

        indexes = [
            models.Index(fields=["token_hash"]),
            models.Index(fields=["expires_at"]),
            models.Index(fields=["revoked"]),
        ]

    def __str__(self):
        return (
            f"RefreshToken(user={self.user_id}, "
            f"store_admin={self.store_admin_id}, revoked={self.revoked})"
        )