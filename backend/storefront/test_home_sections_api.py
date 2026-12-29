from django.urls import reverse

from catalog.models import Category, Product
from orders.test_api import OrderAPITestCase

from .models import StorefrontSettings
from .services import CUSTOM_COUNT


class HomeSectionTests(OrderAPITestCase):

    def setUp(self):
        super().setUp()
        self.cap = self.variant("cap", "20.00", stock=50)
        self.belt = self.variant("belt", "30.00", stock=50)
        self.sock = self.variant("sock", "5.00", stock=50)

    def shop(self, name):
        self.client.credentials()
        data = self.client.get(reverse(f"store-{name}")).data["data"]
        return data, [p["name"] for p in data["products"]]

    def put_latest(self, **data):
        self.as_admin()
        body = {"enabled": True, "placement": "BOTTOM", "title": "", "count": 4, **data}
        return self.client.put(reverse("admin-latest"), body, format="json")

    def put_custom(self, **data):
        self.as_admin()
        body = {"enabled": True, "placement": "BOTTOM", "title": "", "product_ids": [], **data}
        return self.client.put(reverse("admin-custom-section"), body, format="json")

    # --- One request for the home page ---

    def test_home_endpoint_matches_the_separate_endpoints_and_writes_nothing(self):
        self.client.credentials()
        home = self.client.get(reverse("store-home")).data["data"]

        self.assertEqual(
            set(home), {"banners", "categories_section", "latest", "bestsellers", "custom"}
        )
        for key, name in (
            ("banners", "store-banners"),
            ("categories_section", "store-categories-section"),
            ("latest", "store-latest"),
            ("bestsellers", "store-bestsellers"),
            ("custom", "store-custom"),
        ):
            self.assertEqual(home[key], self.client.get(reverse(name)).data["data"], key)

        # Reading the public store never creates the settings row.
        self.assertFalse(StorefrontSettings.objects.exists())

    def test_home_endpoint_follows_the_admins_choices(self):
        self.put_latest(title="Fresh", placement="TOP")
        self.client.credentials()
        home = self.client.get(reverse("store-home")).data["data"]

        self.assertEqual((home["latest"]["title"], home["latest"]["placement"]), ("Fresh", "TOP"))

    # --- Categories ---

    def put_categories(self, **data):
        self.as_admin()
        body = {"enabled": True, "placement": "TOP", "title": "", "category_ids": [], **data}
        return self.client.put(reverse("admin-categories-section"), body, format="json")

    def categories_row(self):
        self.client.credentials()
        return self.client.get(reverse("store-categories-section")).data["data"]

    def test_categories_row_defaults_to_shown_at_the_top_with_its_default_title(self):
        row = self.categories_row()
        self.assertEqual((row["enabled"], row["placement"], row["title"]), (True, "TOP", "Categories"))
        self.assertEqual([c["name"] for c in row["categories"]], ["Shirts"])  # no picks: every top level category
        self.assertFalse(StorefrontSettings.objects.exists())  # reading writes nothing

    def test_categories_row_can_be_retitled_moved_and_hidden(self):
        response = self.put_categories(title="  Shop   by type ", placement="BOTTOM", enabled=False)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["default_title"], "Categories")

        row = self.categories_row()
        self.assertEqual((row["enabled"], row["placement"], row["title"], row["categories"]), (False, "BOTTOM", "Shop by type", []))

        self.put_categories(title="")
        self.assertEqual(self.categories_row()["title"], "Categories")

    def test_categories_row_rejects_bad_input_and_the_old_place(self):
        self.assertEqual(self.put_categories(placement="AFTER_CATEGORIES").status_code, 400)
        self.assertEqual(self.put_categories(title="x" * 61).status_code, 400)

    def test_categories_row_keeps_the_colour_and_other_rows(self):
        self.put_latest(title="Fresh")
        row = StorefrontSettings.objects.get()
        row.categories_color = "#112233"
        row.save()

        self.put_categories(title="Types")
        row.refresh_from_db()
        self.assertEqual((row.categories_color, row.latest_title, row.categories_title), ("#112233", "Fresh", "Types"))

    def test_categories_row_picks_set_which_tiles_show_and_their_order(self):
        pants = Category.objects.create(client=self.store, name="Pants", slug="pants")
        jeans = Category.objects.create(client=self.store, name="Jeans", slug="jeans", parent=pants)
        Category.objects.create(client=self.store, name="Hats", slug="hats")

        response = self.put_categories(category_ids=[jeans.id, self.category.id])
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([p["name"] for p in response.data["data"]["picks"]], ["Jeans", "Shirts"])

        names = lambda: [c["name"] for c in self.categories_row()["categories"]]
        self.assertEqual(names(), ["Jeans", "Shirts"])  # a subcategory can be picked; Pants and Hats are left out

        jeans.status = "INACTIVE"
        jeans.save()
        self.assertEqual(names(), ["Shirts"])  # a hidden pick is skipped

        self.put_categories(category_ids=[])
        self.assertEqual(names(), ["Hats", "Pants", "Shirts"])  # no picks: all top level again
        self.assertFalse(Category.objects.filter(tile_position__isnull=False).exists())

    def test_categories_row_picks_are_checked(self):
        other = Category.objects.create(client=self.other_store, name="Foreign", slug="foreign")
        hidden = Category.objects.create(client=self.store, name="Old", slug="old", status="INACTIVE")

        for ids in ([other.id], [hidden.id], [self.category.id, self.category.id], [99999]):
            self.assertEqual(self.put_categories(category_ids=ids).status_code, 400, ids)

        many = [Category.objects.create(client=self.store, name=f"C{n}", slug=f"c{n}").id for n in range(13)]
        self.assertEqual(self.put_categories(category_ids=many).status_code, 400)

    # --- Latest ---

    def test_latest_defaults_show_the_newest_under_the_default_title(self):
        data, names = self.shop("latest")

        self.assertEqual((data["enabled"], data["placement"], data["title"]), (True, "BOTTOM", "Latest"))
        self.assertEqual(len(names), 4)
        self.assertEqual(names[0], "Sock")  # created last

    def test_latest_can_be_retitled_moved_hidden_and_resized(self):
        response = self.put_latest(title="  Fresh   arrivals ", placement="TOP", count=8)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data["data"]["title"], response.data["data"]["default_title"]), ("Fresh arrivals", "Latest"))

        data, names = self.shop("latest")
        self.assertEqual((data["title"], data["placement"], len(names)), ("Fresh arrivals", "TOP", 4))  # only 4 products exist

        self.put_latest(title="")
        self.assertEqual(self.shop("latest")[0]["title"], "Latest")  # blank goes back to the default

        self.put_latest(enabled=False)
        data, names = self.shop("latest")
        self.assertEqual((data["enabled"], names), (False, []))

    def test_latest_rejects_bad_input(self):
        self.assertEqual(self.put_latest(count=5).status_code, 400)
        self.assertEqual(self.put_latest(placement="MIDDLE").status_code, 400)
        self.assertEqual(self.put_latest(title="x" * 61).status_code, 400)

    # --- Custom ---

    def test_custom_shows_only_the_picks_in_order_with_the_default_or_own_title(self):
        self.assertEqual(self.shop("custom")[1], [])

        self.put_custom(product_ids=[self.sock.product_id, self.cap.product_id], enabled=True)
        data, names = self.shop("custom")
        self.assertEqual((names, data["title"]), (["Sock", "Cap"], "Featured"))

        self.put_custom(product_ids=[self.cap.product_id], title="Summer picks")
        data, names = self.shop("custom")
        self.assertEqual((names, data["title"]), (["Cap"], "Summer picks"))
        self.assertFalse(Product.objects.get(id=self.sock.product_id).custom_position is not None)

    def test_custom_is_off_until_switched_on_and_hidden_picks_are_skipped(self):
        self.put_custom(product_ids=[self.cap.product_id], enabled=False)
        self.assertEqual(self.shop("custom")[1], [])

        self.put_custom(product_ids=[self.cap.product_id], enabled=True)
        Product.objects.filter(id=self.cap.product_id).update(status="ARCHIVED")
        self.assertEqual(self.shop("custom")[1], [])

        self.as_admin()
        picks = self.client.get(reverse("admin-custom-section")).data["data"]["picks"]
        self.assertEqual([(p["name"], p["status"]) for p in picks], [("Cap", "ARCHIVED")])

    def test_custom_bad_picks_are_rejected(self):
        draft = Product.objects.create(client=self.store, category=self.category, name="Draft", slug="draft")

        self.assertEqual(self.put_custom(product_ids=[draft.id]).status_code, 400)
        self.assertEqual(self.put_custom(product_ids=[self.cap.product_id] * 2).status_code, 400)
        self.assertEqual(self.put_custom(product_ids=list(range(1, CUSTOM_COUNT + 2))).status_code, 400)
        self.assertFalse(Product.objects.exclude(custom_position=None).exists())

    # --- Bestsellers title, and everything is private to the store and the admin ---

    def test_bestsellers_title(self):
        self.sell = lambda v, q: self.make_order((v, q))
        self.sell(self.cap, 1)
        self.assertEqual(self.shop("bestsellers")[0]["title"], "Bestsellers")

        self.as_admin()
        body = {"enabled": True, "placement": "BOTTOM", "product_ids": [], "title": "Top picks"}
        self.assertEqual(self.client.put(reverse("admin-bestsellers"), body, format="json").status_code, 200)
        self.assertEqual(self.shop("bestsellers")[0]["title"], "Top picks")

    def test_admin_only_and_per_store(self):
        self.put_latest(title="Mine")
        self.assertEqual(StorefrontSettings.objects.filter(client=self.other_store).count(), 0)

        self.client.credentials()
        for name in ("admin-latest", "admin-custom-section"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 401)
            self.assertEqual(self.client.put(reverse(name), {}, format="json").status_code, 401)

        self.as_customer()
        self.assertEqual(self.client.get(reverse("admin-latest")).status_code, 401)
