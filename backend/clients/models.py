from django.db import models


class Client(models.Model):

    class Status(models.TextChoices):
        ACTIVE = "active"
        INACTIVE = "inactive"

    name = models.CharField(max_length=300)

    email = models.EmailField(
        max_length=255,
        unique=True,
    )

    domain = models.CharField(
        max_length=255,
        unique=True,
    )

    details = models.JSONField(default=dict)

    status = models.CharField(max_length=10, choices=Status.choices)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        db_table = "clients"

    def __str__(self):
        return self.name