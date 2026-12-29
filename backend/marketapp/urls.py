from django.conf import settings
from django.urls import include, path
from django.views.static import serve

urlpatterns = [
    path("api/auth/", include("user_authentication.urls")),
    path("api/users/", include("users.urls")),
    path("api/admin/", include("store_admins.urls")),
    path("api/admin/clients/", include("clients.urls")),
    path("api/admin/categories/", include("catalog.urls")),
    path("api/admin/banners/", include("storefront.banner_urls")),
    path("api/admin/bestsellers/", include("storefront.bestseller_urls")),
    path("api/admin/categories-section/", include("storefront.categories_section_urls")),
    path("api/admin/latest/", include("storefront.latest_urls")),
    path("api/admin/custom-section/", include("storefront.custom_section_urls")),
    path("api/admin/reviews/", include("reviews.urls")),
    path("api/admin/policies/", include("policies.urls")),
    path("api/admin/theme/", include("storefront.theme_urls")),
    path("api/admin/products/", include("catalog.product_urls")),
    path("api/admin/customers/", include("users.admin_urls")),
    path("api/admin/orders/", include("orders.admin_urls")),
    path("api/store/", include("storefront.urls")),
    path("api/store/", include("reviews.store_urls")),
    path("api/store/", include("policies.store_urls")),
    path("api/store/", include("orders.store_urls")),
]

if settings.DEBUG:
    # In production the web server serves uploads instead.
    urlpatterns += [
        path("media/<path:path>", serve, {"document_root": settings.MEDIA_ROOT}),
    ]
