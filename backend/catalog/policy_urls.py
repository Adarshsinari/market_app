from django.urls import path

from .policy_views import AdminPolicyDetailView, AdminPolicyListView

urlpatterns = [
    path("", AdminPolicyListView.as_view(), name="admin-policies"),
    path("<slug:slug>/", AdminPolicyDetailView.as_view(), name="admin-policy"),
]
