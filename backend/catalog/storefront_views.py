from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response

from user_authentication.views import PublicAPIView

from . import storefront_payloads as payloads
from .storefront_serializers import (
    StoreProductCardSerializer,
    StoreProductFilterSerializer,
    StoreProductSerializer,
)
from .storefront_services import StorefrontService
from .theme_services import ThemeService


class StorePagination(LimitOffsetPagination):
    default_limit = 12
    max_limit = 48


class StoreInfoView(PublicAPIView):
    """GET /api/store/"""

    def get(self, request):
        return Response(
            {
                "message": "Store retrieved successfully.",
                "data": {"name": request.client.name, "theme": ThemeService.current(request.client, public=True)},
            }
        )


class StoreBannerListView(PublicAPIView):
    """GET /api/store/banners/ — the home page slides, in order."""

    def get(self, request):
        return Response({"data": payloads.banners(request.client)})


class StoreBestsellersView(PublicAPIView):
    """GET /api/store/bestsellers/ — the admin's picks, then the top sellers, plus where to show them."""

    def get(self, request):
        return Response({"data": payloads.bestsellers(request.client)})


class StoreHomeView(PublicAPIView):
    """
    GET /api/store/home/ — everything the home page needs in one request: the slides and the four rows.
    Each part has the same shape as its own endpoint (banners/, categories-section/, latest/, bestsellers/, custom/).
    """

    def get(self, request):
        client = request.client

        return Response(
            {
                "data": {
                    "banners": payloads.banners(client),
                    "categories_section": payloads.categories_section(client),
                    "latest": payloads.latest(client),
                    "bestsellers": payloads.bestsellers(client),
                    "custom": payloads.custom(client),
                }
            }
        )


class StoreCategoryListView(PublicAPIView):
    """GET /api/store/categories/"""

    def get(self, request):

        def serialize(nodes):
            return [
                {
                    "id": node["category"].id,
                    "name": node["category"].name,
                    "slug": node["category"].slug,
                    "image": node["category"].image.url if node["category"].image else None,
                    "children": serialize(node["children"]),
                }
                for node in nodes
            ]

        return Response(
            {
                "message": "Categories retrieved successfully.",
                "data": serialize(StorefrontService.category_tree(request.client)),
            }
        )


class StoreProductListView(PublicAPIView):
    """GET /api/store/products/?category=<slug>&q=&ordering=newest|price_asc|price_desc|rating&min_price=&max_price=&in_stock=&limit=&offset="""

    def get(self, request):
        filters = StoreProductFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)

        data = filters.validated_data

        products = StorefrontService.products(
            request.client,
            category_slug=data.get("category"),
            q=data.get("q"),
            ordering=data["ordering"],
            min_price=data.get("min_price"),
            max_price=data.get("max_price"),
            in_stock=data["in_stock"],
        )

        paginator = StorePagination()
        page = paginator.paginate_queryset(products, request, view=self)

        return Response(
            {
                "message": "Products retrieved successfully.",
                "data": StoreProductCardSerializer(page, many=True).data,
                "count": paginator.count,
                "next": paginator.get_next_link(),
                "previous": paginator.get_previous_link(),
            }
        )


class StoreSimilarProductsView(PublicAPIView):
    """GET /api/store/products/<slug>/similar/ — other products like this one."""

    def get(self, request, slug):
        product, _ = StorefrontService.product(request.client, slug)

        return Response(
            {"data": StoreProductCardSerializer(StorefrontService.similar(request.client, product), many=True).data}
        )


class StoreProductDetailView(PublicAPIView):
    """GET /api/store/products/<slug>/"""

    def get(self, request, slug):
        product, path = StorefrontService.product(request.client, slug)

        return Response(
            {
                "message": "Product retrieved successfully.",
                "data": StoreProductSerializer(
                    product, context={"category_path": path}
                ).data,
            }
        )
