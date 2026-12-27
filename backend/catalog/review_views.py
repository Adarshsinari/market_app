from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from store_admins.views import StoreAdminAPIView
from user_authentication.views import PublicAPIView

from .review_serializers import (
    AdminReviewFilterSerializer,
    AdminReviewSerializer,
    AdminReviewStatusSerializer,
    MyReviewSerializer,
    PublicReviewSerializer,
    ReviewWriteSerializer,
)
from .review_services import AdminReviewService, ReviewService


class ReviewPagination(LimitOffsetPagination):
    default_limit = 5
    max_limit = 20


class ProductReviewListView(PublicAPIView):
    """GET /api/store/products/<slug>/reviews/ — the summary and one page of reviews."""

    def get(self, request, slug):
        product = ReviewService.visible_product(request.client, slug)

        paginator = ReviewPagination()
        page = paginator.paginate_queryset(ReviewService.listing(product), request, view=self)

        return Response(
            {
                "data": PublicReviewSerializer(page, many=True).data,
                "count": paginator.count,
                "summary": ReviewService.summary(product),
            }
        )


class MyReviewView(APIView):
    """GET, PUT, DELETE /api/store/products/<slug>/reviews/mine/ for the signed-in customer."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "review_write"

    def get_throttles(self):
        # Reading your own review is not limited.
        return super().get_throttles() if self.request.method != "GET" else []

    def get(self, request, slug):
        product = ReviewService.visible_product(request.client, slug)
        mine = ReviewService.mine(request.client, request.user, product)

        return Response(
            {
                "data": {
                    "can_review": mine["can_review"],
                    "review": MyReviewSerializer(mine["review"]).data if mine["review"] else None,
                }
            }
        )

    def put(self, request, slug):
        product = ReviewService.visible_product(request.client, slug)
        serializer = ReviewWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        review = ReviewService.save(request.client, request.user, product, **serializer.validated_data)

        return Response({"message": "Review saved.", "data": MyReviewSerializer(review).data})

    def delete(self, request, slug):
        product = ReviewService.visible_product(request.client, slug)
        ReviewService.delete(request.client, request.user, product)

        return Response({"message": "Review deleted."})


class AdminReviewListView(StoreAdminAPIView):
    """GET /api/admin/reviews/?status=&rating=&q=&limit=&offset="""

    def get(self, request):
        filters = AdminReviewFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)

        paginator = ReviewPagination()
        paginator.default_limit = 20
        paginator.max_limit = 50
        page = paginator.paginate_queryset(
            AdminReviewService.queryset(request.client, **filters.validated_data), request, view=self
        )

        return Response(
            {"data": AdminReviewSerializer(page, many=True).data, "count": paginator.count}
        )


class AdminReviewStatusView(StoreAdminAPIView):
    """PATCH /api/admin/reviews/<id>/ with {"status": "INACTIVE" | "ACTIVE"} hides or shows a review."""

    def patch(self, request, review_id):
        serializer = AdminReviewStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        review = AdminReviewService.set_status(request.client, review_id, serializer.validated_data["status"])

        return Response({"message": "Review updated.", "data": AdminReviewSerializer(review).data})
