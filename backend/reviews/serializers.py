from rest_framework import serializers

from .models import ProductReview


def first_name(user):
    """Public reviews show a first name only."""
    return (user.name or "").split(" ")[0] or "Customer"


class ReviewWriteSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class PublicReviewSerializer(serializers.ModelSerializer):

    author = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = ["id", "rating", "comment", "author", "created_at"]

    def get_author(self, review):
        return first_name(review.user)


class MyReviewSerializer(serializers.ModelSerializer):
    """The customer's own review, including whether the store hid it."""

    class Meta:
        model = ProductReview
        fields = ["id", "rating", "comment", "status", "created_at", "updated_at"]


class AdminReviewSerializer(serializers.ModelSerializer):

    product = serializers.SerializerMethodField()
    customer = serializers.SerializerMethodField()

    class Meta:
        model = ProductReview
        fields = ["id", "rating", "comment", "status", "product", "customer", "created_at"]

    def get_product(self, review):
        return {"id": review.product_id, "name": review.product.name, "slug": review.product.slug}

    def get_customer(self, review):
        user = review.user

        return {"id": user.id, "name": user.name, "email": user.email}


class AdminReviewFilterSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ProductReview.Status.choices, required=False)
    rating = serializers.IntegerField(min_value=1, max_value=5, required=False)
    q = serializers.CharField(required=False)


class AdminReviewStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ProductReview.Status.choices)
