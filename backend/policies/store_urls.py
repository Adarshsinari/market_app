from django.urls import path

from .views import StorePolicyView


# Mounted under /api/store/.
urlpatterns = [
    path("policies/<slug:slug>/", StorePolicyView.as_view(), name="store-policy"),
]
