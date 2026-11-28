from django.db import models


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

        indexes = [
            models.Index(fields=["token_hash"]),
            models.Index(fields=["expires_at"]),
            models.Index(fields=["revoked"]),
        ]

    def __str__(self):
        return f"RefreshToken(user={self.user_id}, revoked={self.revoked})"