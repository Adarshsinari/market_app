from django.urls import path

from .review_views import AdminReviewListView, AdminReviewStatusView

urlpatterns = [
    path("", AdminReviewListView.as_view(), name="admin-reviews"),
    path("<int:review_id>/", AdminReviewStatusView.as_view(), name="admin-review"),
]
