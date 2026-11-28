from django.urls import include, path

urlpatterns = [
    path("api/auth/", include("user_authentication.urls")),
    path("api/users/", include("users.urls")),
]
