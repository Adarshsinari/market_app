from django.conf import settings
from django.urls import include, path
from django.views.static import serve

urlpatterns = [
    path("api/auth/", include("user_authentication.urls")),
    path("api/users/", include("users.urls")),
    path("api/admin/", include("store_admins.urls")),
    path("api/admin/clients/", include("clients.urls")),
    path("api/admin/categories/", include("catalog.urls")),
    path("api/admin/banners/", include("catalog.banner_urls")),
    path("api/admin/bestsellers/", include("catalog.bestseller_urls")),
    path("api/admin/categories-section/", include("catalog.categories_section_urls")),
    path("api/admin/latest/", include("catalog.latest_urls")),
    path("api/admin/custom-section/", include("catalog.custom_section_urls")),
    path("api/admin/reviews/", include("catalog.review_urls")),
    path("api/admin/policies/", include("catalog.policy_urls")),
    path("api/admin/theme/", include("catalog.theme_urls")),
    path("api/admin/products/", include("catalog.product_urls")),
    path("api/admin/customers/", include("users.admin_urls")),
    path("api/admin/orders/", include("orders.admin_urls")),
    path("api/store/", include("catalog.storefront_urls")),
    path("api/store/", include("orders.store_urls")),
]

if settings.DEBUG:
    # In production the web server serves uploads instead.
    urlpatterns += [
        path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
