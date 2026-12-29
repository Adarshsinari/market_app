from django.db import transaction
from django.db.models import Avg, Count, Q
from rest_framework.exceptions import NotFound, PermissionDenied

from catalog.models import Product
from catalog.product_services import save_checked
from storefront.services import StorefrontService

from .models import ProductReview


class ReviewService:
    """
    Ratings and comments on products. Only customers who bought a product can
    review it, one review each. Hiding is the admin's tool (INACTIVE); only
    ACTIVE reviews are public and counted.
    """

    @classmethod
    def visible_product(cls, client, slug):
        product = StorefrontService.products(client).filter(slug=slug).first()

        if not product:
            raise NotFound("Product not found.")

        return product

    @staticmethod
    def has_bought(client, user, product):
        from orders.models import Order, OrderItem

        return (
            OrderItem.objects.filter(client=client, order__user=user, variant__product=product)
            .exclude(order__status=Order.Status.CANCELLED)
            .exists()
        )

    @classmethod
    def public(cls, product):
        return ProductReview.objects.filter(product=product, status=ProductReview.Status.ACTIVE)

    @classmethod
    def summary(cls, product):
        """Average, count and how many reviews gave each star, in two small queries."""
        reviews = cls.public(product)
        total = reviews.aggregate(average=Avg("rating"), count=Count("id"))
        by_star = dict(reviews.values_list("rating").annotate(n=Count("id")))

        return {
            "average": round(total["average"], 1) if total["average"] is not None else None,
            "count": total["count"],
            "stars": {str(star): by_star.get(star, 0) for star in (5, 4, 3, 2, 1)},
        }

    @classmethod
    def listing(cls, product):
        return cls.public(product).select_related("user").order_by("-created_at", "-id")

    @classmethod
    def mine(cls, client, user, product):
        review = ProductReview.objects.filter(client=client, product=product, user=user).first()

        return {"can_review": cls.has_bought(client, user, product), "review": review}

    @classmethod
    @transaction.atomic
    def save(cls, client, user, product, rating, comment):
        """Create the customer's review or change the one they have."""

        if not cls.has_bought(client, user, product):
            raise PermissionDenied("Only customers who bought this product can review it.")

        # Locking the product serialises two quick submits from the same customer.
        Product.objects.select_for_update().filter(id=product.id).first()

        review = ProductReview.objects.filter(product=product, user=user).first()

        # Editing never un-hides a review the admin has hidden.
        review = review or ProductReview(client=client, product=product, user=user)
        review.rating = rating
        review.comment = comment.strip()

        return save_checked(review)

    @classmethod
    def delete(cls, client, user, product):
        deleted, _ = ProductReview.objects.filter(client=client, product=product, user=user).delete()

        if not deleted:
            raise NotFound("You have not reviewed this product.")


class AdminReviewService:

    @classmethod
    def queryset(cls, client, status=None, rating=None, q=None):
        reviews = (
            ProductReview.objects.filter(client=client)
            .select_related("product", "user")
            .order_by("-created_at", "-id")
        )

        if status:
            reviews = reviews.filter(status=status)

        if rating:
            reviews = reviews.filter(rating=rating)

        if q:
            reviews = reviews.filter(
                Q(comment__icontains=q) | Q(product__name__icontains=q) | Q(user__email__icontains=q)
            )

        return reviews

    @classmethod
    @transaction.atomic
    def set_status(cls, client, review_id, status):
        review = cls.queryset(client).select_for_update(of=("self",)).filter(id=review_id).first()

        if not review:
            raise NotFound("Review not found.")

        review.status = status

        return save_checked(review)
