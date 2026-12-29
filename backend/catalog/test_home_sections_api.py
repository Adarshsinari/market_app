from django.urls import reverse

from orders.test_api import OrderAPITestCase

from .models import Product, StorefrontSettings
from .storefront_services import CUSTOM_COUNT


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

    # --- Latest ---

    def test_latest_defaults_show_the_newest_under_the_default_title(self):
        data, names = self.shop("latest")

        self.assertEqual((data["enabled"], data["placement"], data["title"]), (True, "BOTTOM", "New Arrivals"))
        self.assertEqual(len(names), 4)
        self.assertEqual(names[0], "Sock")  # created last

    def test_latest_can_be_retitled_moved_hidden_and_resized(self):
        response = self.put_latest(title="  Fresh   arrivals ", placement="TOP", count=8)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data["data"]["title"], response.data["data"]["default_title"]), ("Fresh arrivals", "New Arrivals"))

        data, names = self.shop("latest")
        self.assertEqual((data["title"], data["placement"], len(names)), ("Fresh arrivals", "TOP", 4))  # only 4 products exist

        self.put_latest(title="")
        self.assertEqual(self.shop("latest")[0]["title"], "New Arrivals")  # blank goes back to the default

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
