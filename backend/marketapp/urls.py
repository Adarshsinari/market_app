from django.urls import include, path

urlpatterns = [
    path("api/auth/", include("user_authentication.urls")),
    path("api/users/", include("users.urls")),
    path("api/admin/", include("store_admins.urls")),
    path("api/admin/categories/", include("catalog.urls")),
    path("api/admin/products/", include("catalog.product_urls")),
]
