import shutil
import tempfile

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.models import Category, Product, ProductImage, ProductVariant
from clients.models import Client


MEDIA_ROOT = tempfile.mkdtemp()

ACTIVE = "ACTIVE"
INACTIVE = "INACTIVE"


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class StorefrontAPITests(APITestCase):
    """The storefront is public: none of these requests sign in."""

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        # TenantMiddleware currently resolves every request to Client id=1.
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)
        self.shoes = self.category("Shoes")
        self.boots = self.category("Boots", parent=self.shoes)

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def category(self, name, parent=None, client=None, **fields):
        return Category.objects.create(
            client=client or self.store,
            name=name,
            slug=name.lower().replace(" ", "-"),
            parent=parent,
            **fields,
        )

    def product(self, name, category=None, price="10.00", stock=5, status=ACTIVE, client=None, **fields):
        client = client or self.store
        product = Product.objects.create(
            client=client,
            category=category or self.shoes,
            name=name,
            slug=name.lower().replace(" ", "-"),
            status=status,
            **fields,
        )
        if price is not None:
            self.variant(product, f"{product.slug}-1", price=price, stock=stock)
        return product

    def variant(self, product, sku, price="10.00", stock=5, status=ACTIVE, **options):
        return ProductVariant.objects.create(
            client=product.client, product=product, sku=sku, price=price,
            stock_quantity=stock, status=status, options=options,
        )

    def image(self, product, name="a.png", variant=None, status=ACTIVE, sort_order=0):
        return ProductImage.objects.create(
            client=product.client, product=product, variant=variant,
            image=f"products/{name}", status=status, sort_order=sort_order,
        )

    def names(self, **params):
        response = self.client.get(reverse("store-products"), params)
        self.assertEqual(response.status_code, 200, response.data)
        return [product["name"] for product in response.data["data"]]

    def similar(self, slug, **params):
        response = self.client.get(reverse("store-similar-products", args=[slug]), params)
        self.assertEqual(response.status_code, 200, response.data)
        return [p["name"] for p in response.data["data"]]

    def test_similar_products_start_in_the_same_category_then_widen(self):
        self.product("Boot A", category=self.boots)
        self.product("Boot B", category=self.boots)
        self.product("Shoe A")  # in the parent category
        self.product("Bag", category=self.category("Bags"))  # somewhere else entirely

        # Same category first, then the parent category (which also holds the boots).
        self.assertEqual(self.similar("boot-a"), ["Boot B", "Shoe A"])
        self.assertEqual(self.similar("shoe-a"), ["Boot B", "Boot A"])  # subcategories count as nearby
        self.assertEqual(self.similar("bag"), [])

    def test_similar_leaves_out_the_product_itself_and_anything_hidden(self):
        self.product("Boot A", category=self.boots)
        self.product("Boot B", category=self.boots)
        self.product("Draft boot", category=self.boots, status="DRAFT")
        self.product("No variants", category=self.boots, price=None)

        self.assertEqual(self.similar("boot-a"), ["Boot B"])

    def test_similar_prefers_in_stock_and_is_capped(self):
        self.product("Main", category=self.boots)
        self.product("Gone", category=self.boots, stock=0)
        for number in range(5):
            self.product(f"Boot {number}", category=self.boots)

        names = self.similar("main")

        self.assertEqual(len(names), 4)
        self.assertNotIn("Gone", names)

    def test_similar_for_a_hidden_or_unknown_product_is_404(self):
        self.product("Draft", status="DRAFT")

        for slug in ("draft", "nothing"):
            self.assertEqual(self.client.get(reverse("store-similar-products", args=[slug])).status_code, 404)

    def test_price_and_stock_filters(self):
        self.product("Cheap", price="10.00")
        self.product("Mid", price="50.00")
        self.product("Dear", price="90.00")
        self.product("Gone", price="60.00", stock=0)

        self.assertEqual(sorted(self.names(min_price="50")), ["Dear", "Gone", "Mid"])
        self.assertEqual(sorted(self.names(max_price="50")), ["Cheap", "Mid"])
        self.assertEqual(self.names(min_price="20", max_price="70", ordering="price_asc"), ["Mid", "Gone"])
        self.assertEqual(sorted(self.names(in_stock="true")), ["Cheap", "Dear", "Mid"])
        self.assertEqual(self.names(in_stock="true", max_price="20"), ["Cheap"])
        self.assertEqual(self.client.get(reverse("store-products"), {"min_price": "-1"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("store-products"), {"max_price": "abc"}).status_code, 400)

    def test_filters_work_with_search_and_category(self):
        self.product("Red boot", category=self.boots, price="30.00")
        self.product("Red shoe", price="80.00")
        self.product("Blue boot", category=self.boots, price="30.00")

        self.assertEqual(sorted(self.names(q="red", category="shoes")), ["Red boot", "Red shoe"])
        self.assertEqual(self.names(q="red", category="boots"), ["Red boot"])
        self.assertEqual(self.names(q="red", max_price="50"), ["Red boot"])

    def test_low_stock_flag_hides_the_count(self):
        product = self.product("Runner", price=None)
        self.variant(product, "r-1", stock=0, size="S")
        self.variant(product, "r-2", stock=3, size="M")
        self.variant(product, "r-3", stock=50, size="L")

        variants = self.client.get(reverse("store-product", args=["runner"])).data["data"]["variants"]

        self.assertEqual([(v["in_stock"], v["low_stock"]) for v in variants], [(False, False), (True, True), (True, False)])
        self.assertNotIn("stock_quantity", variants[0])

    def test_everything_is_public_and_returns_the_stores_name(self):
        self.product("Runner")

        info = self.client.get(reverse("store-info")).data["data"]
        self.assertEqual(info["name"], "Store 1")
        self.assertEqual(set(info), {"name", "theme"})
        self.assertEqual(self.client.get(reverse("store-categories")).status_code, 200)
        self.assertEqual(self.client.get(reverse("store-products")).status_code, 200)
        self.assertEqual(self.client.get(reverse("store-product", args=["runner"])).status_code, 200)

    def test_only_visible_categories_are_listed(self):
        self.category("Hidden", status=INACTIVE)
        inactive_parent = self.category("Old", status=INACTIVE)
        # Reactivated on its own, but still under an inactive parent.
        self.category("Orphan", parent=inactive_parent)
        self.category("Other store", client=self.other_store)

        tree = self.client.get(reverse("store-categories")).data["data"]

        self.assertEqual([c["name"] for c in tree], ["Shoes"])
        self.assertEqual([c["name"] for c in tree[0]["children"]], ["Boots"])
        self.assertEqual(set(tree[0]), {"id", "name", "slug", "image", "children"})

    def test_only_sellable_products_are_listed(self):
        self.product("Runner")
        self.product("Draft", status="DRAFT")
        self.product("Archived", status="ARCHIVED")
        self.product("No variants", price=None)
        no_active = self.product("No active variant", price=None)
        self.variant(no_active, "x", status=INACTIVE)
        self.product("Hidden category", category=self.category("Hidden", status=INACTIVE))
        old = self.category("Old", status=INACTIVE)
        self.product("Under inactive parent", category=self.category("Child", parent=old))
        self.product("Foreign", category=self.category("F", client=self.other_store), client=self.other_store)

        self.assertEqual(self.names(), ["Runner"])

    def test_cards_show_the_lowest_active_price_and_stock(self):
        product = self.product("Runner", price="30.00", stock=0)
        self.variant(product, "cheap", price="20.50", stock=2, size="S")
        self.variant(product, "gone", price="1.00", stock=9, status=INACTIVE, size="XS")
        self.product("Sold out", price="5.00", stock=0)

        cards = {c["name"]: c for c in self.client.get(reverse("store-products")).data["data"]}

        self.assertEqual(cards["Runner"]["price_from"], "20.50")
        self.assertTrue(cards["Runner"]["in_stock"])
        self.assertFalse(cards["Sold out"]["in_stock"])
        self.assertEqual(
            set(cards["Runner"]), {"id", "name", "slug", "price_from", "in_stock", "image", "rating_avg", "rating_count"}
        )

    def test_card_image_is_the_first_active_one(self):
        product = self.product("Runner")
        self.image(product, "hidden.png", status=INACTIVE, sort_order=0)
        self.image(product, "second.png", sort_order=2)
        self.image(product, "first.png", sort_order=1)
        self.product("Plain")

        cards = {c["name"]: c for c in self.client.get(reverse("store-products")).data["data"]}

        self.assertEqual(cards["Runner"]["image"], "/media/products/first.png")
        self.assertIsNone(cards["Plain"]["image"])

    def test_category_filter_includes_subcategories(self):
        self.product("Shoe", category=self.shoes)
        self.product("Boot", category=self.boots)
        self.product("Hat", category=self.category("Hats"))

        self.assertEqual(sorted(self.names(category="shoes")), ["Boot", "Shoe"])
        self.assertEqual(self.names(category="boots"), ["Boot"])

        self.category("Hidden", status=INACTIVE)

        for slug in ("nope", "hidden"):
            response = self.client.get(reverse("store-products"), {"category": slug})
            self.assertEqual(response.status_code, 404)

    def test_search_matches_name_or_description(self):
        self.product("Trail Runner", description="Light")
        self.product("Boot", description="Great for the trail")
        self.product("Hat")

        self.assertEqual(sorted(self.names(q="trail")), ["Boot", "Trail Runner"])
        self.assertEqual(self.names(q="zzz"), [])

    def test_ordering(self):
        self.product("B", price="20.00")
        self.product("C", price="5.00")
        self.product("A", price="10.00")

        self.assertEqual(self.names(), ["A", "C", "B"])
        self.assertEqual(self.names(ordering="newest"), ["A", "C", "B"])
        self.assertEqual(self.names(ordering="price_asc"), ["C", "A", "B"])
        self.assertEqual(self.names(ordering="price_desc"), ["B", "A", "C"])
        self.assertEqual(self.client.get(reverse("store-products"), {"ordering": "name"}).status_code, 400)  # no longer offered
        self.assertEqual(self.client.get(reverse("store-products"), {"ordering": "x"}).status_code, 400)

    def test_pagination(self):
        for number in range(15):
            self.product(f"P{number:02d}")

        first = self.client.get(reverse("store-products")).data
        self.assertEqual((first["count"], len(first["data"])), (15, 12))
        self.assertIsNotNone(first["next"])

        rest = self.client.get(reverse("store-products"), {"offset": 12}).data
        self.assertEqual(len(rest["data"]), 3)

        capped = self.client.get(reverse("store-products"), {"limit": 500}).data
        self.assertEqual(len(capped["data"]), 15)

    def test_list_uses_a_fixed_number_of_queries(self):
        for number in range(5):
            product = self.product(f"P{number}")
            self.image(product, f"{number}.png")

        with self.assertNumQueries(5):
            self.client.get(reverse("store-products"))

    def test_detail_shows_active_variants_images_and_path(self):
        product = self.product("Runner", category=self.boots, description="Light", attributes={"material": "mesh"}, price=None)
        blue = self.variant(product, "blue", price="20.00", stock=3, color="Blue")
        self.variant(product, "red", price="25.00", stock=0, color="Red", compare_at_price=None)
        self.variant(product, "old", status=INACTIVE, color="Old")
        self.image(product, "b.png", variant=blue, sort_order=1)
        self.image(product, "a.png", sort_order=0)
        self.image(product, "gone.png", status=INACTIVE)

        data = self.client.get(reverse("store-product", args=["runner"])).data["data"]

        self.assertEqual(data["description"], "Light")
        self.assertEqual(data["attributes"], {"material": "mesh"})
        self.assertEqual(data["price_from"], "20.00")
        self.assertEqual([c["slug"] for c in data["category_path"]], ["shoes", "boots"])
        self.assertEqual([v["sku"] for v in data["variants"]], ["blue", "red"])
        self.assertEqual([v["in_stock"] for v in data["variants"]], [True, False])
        self.assertEqual(
            [(i["url"], i["variant_id"]) for i in data["images"]],
            [("/media/products/a.png", None), ("/media/products/b.png", blue.id)],
        )

    def test_private_fields_are_never_exposed(self):
        product = self.product("Runner")
        self.image(product)

        data = self.client.get(reverse("store-product", args=["runner"])).data["data"]

        for field in ("status", "client", "client_id", "created_at", "updated_at"):
            self.assertNotIn(field, data)
        for variant in data["variants"]:
            self.assertNotIn("stock_quantity", variant)
            self.assertNotIn("status", variant)
        for image in data["images"]:
            self.assertNotIn("status", image)

    def test_hidden_products_return_404(self):
        self.product("Draft", status="DRAFT")
        self.product("Archived", status="ARCHIVED")
        self.product("No variants", price=None)
        self.product("Hidden", category=self.category("Hid", status=INACTIVE))
        self.product("Foreign", category=self.category("F", client=self.other_store), client=self.other_store)

        for slug in ("draft", "archived", "no-variants", "hidden", "foreign", "missing"):
            response = self.client.get(reverse("store-product", args=[slug]))
            self.assertEqual(response.status_code, 404, slug)
