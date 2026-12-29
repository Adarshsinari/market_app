from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class ProductReview(models.Model):
    """
    A customer's star rating and comment on a product. One per customer per
    product. The admin hides a review by setting it INACTIVE; the customer can
    delete their own, which really removes it (it is their own words).
    """

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"

    client = models.ForeignKey(
        "clients.Client",
        db_column="client_id",
        on_delete=models.CASCADE,
        related_name="product_reviews",
    )

    product = models.ForeignKey(
        "catalog.Product",
        db_column="product_id",
        on_delete=models.CASCADE,
        related_name="reviews",
    )

    user = models.ForeignKey(
        "users.User",
        db_column="user_id",
        on_delete=models.CASCADE,
        related_name="product_reviews",
    )

    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    comment = models.TextField(blank=True, validators=[MaxLengthValidator(1000)])

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "product_reviews"

        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                name="product_reviews_product_id_user_id_unique",
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name="product_reviews_rating_between_1_and_5",
            ),
        ]

        indexes = [
            models.Index(fields=["product", "status"], name="product_reviews_product_status"),
        ]

    def clean(self):
        errors = {}

        if self.product_id and self.product.client_id != self.client_id:
            errors["product"] = "Product belongs to another store."

        if self.user_id and self.user.client_id != self.client_id:
            errors["user"] = "Customer belongs to another store."

        if errors:
            raise ValidationError(errors)
