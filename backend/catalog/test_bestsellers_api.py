from django.core.cache import cache
from django.urls import reverse

from orders.test_api import OrderAPITestCase

from .models import Product, StorefrontSettings
from .storefront_services import BESTSELLER_COUNT, BESTSELLER_MIN_SHOWN


class BestsellerTests(OrderAPITestCase):

    def setUp(self):
        super().setUp()
        self.cap = self.variant("cap", "20.00", stock=50)
        self.belt = self.variant("belt", "30.00", stock=50)
        self.sock = self.variant("sock", "5.00", stock=50)

    def shop(self):
        self.client.credentials()
        data = self.client.get(reverse("store-bestsellers")).data["data"]
        return data, [p["name"] for p in data["products"]]

    def admin_put(self, **data):
        self.as_admin()
        body = {"enabled": True, "placement": "AFTER_LATEST", "product_ids": [], **data}
        return self.client.put(reverse("admin-bestsellers"), body, format="json")

    def sell(self, variant, quantity, **extra):
        return self.make_order((variant, quantity), **extra)

    def test_top_sellers_fill_in_when_nothing_is_picked(self):
        self.sell(self.cap, 5)
        self.sell(self.belt, 9)
        self.sell(self.sock, 2)

        data, names = self.shop()

        self.assertEqual(names, ["Belt", "Cap", "Sock"])  # most units first; the unsold shirt is left out
        self.assertEqual((data["enabled"], data["placement"]), (True, "AFTER_LATEST"))

    def test_cancelled_orders_and_hidden_products_do_not_count(self):
        gone = self.sell(self.belt, 9)
        self.sell(self.cap, 1)
        self.as_admin()
        self.client.post(reverse("admin-order-status", args=[gone["number"]]), {"status": "CANCELLED"}, format="json")
        self.sell(self.sock, 8)
        Product.objects.filter(slug="sock").update(status="DRAFT")

        self.assertEqual(self.shop()[1], ["Cap"])

    def test_picks_come_first_in_their_order_then_sales_fill_the_rest(self):
        self.sell(self.belt, 9)
        self.sell(self.cap, 5)
        shirt, sock = self.shirt.product, self.sock.product

        response = self.admin_put(product_ids=[sock.id, shirt.id])

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([p["name"] for p in response.data["data"]["picks"]], ["Sock", "Shirt"])
        self.assertEqual(self.shop()[1], ["Sock", "Shirt", "Belt", "Cap"])

    def test_replacing_picks_clears_the_old_ones(self):
        self.admin_put(product_ids=[self.cap.product_id, self.belt.product_id])
        self.admin_put(product_ids=[self.belt.product_id])

        positions = dict(Product.objects.exclude(bestseller_position=None).values_list("name", "bestseller_position"))
        self.assertEqual(positions, {"Belt": 0})
        self.assertEqual(self.shop()[1], ["Belt"])

    def test_hide_and_move_the_section(self):
        self.sell(self.cap, 1)

        self.admin_put(enabled=False, placement="TOP")
        data, names = self.shop()
        self.assertEqual((data["enabled"], data["placement"], names), (False, "TOP", []))

        self.admin_put(enabled=True, placement="AFTER_CATEGORIES")
        data, names = self.shop()
        self.assertEqual((data["enabled"], data["placement"], names), (True, "AFTER_CATEGORIES", ["Cap"]))

    def test_picks_that_are_not_visible_are_skipped_but_kept(self):
        self.admin_put(product_ids=[self.cap.product_id])
        Product.objects.filter(id=self.cap.product_id).update(status="ARCHIVED")

        self.assertEqual(self.shop()[1], [])
        self.as_admin()
        picks = self.client.get(reverse("admin-bestsellers")).data["data"]["picks"]
        self.assertEqual([(p["name"], p["status"]) for p in picks], [("Cap", "ARCHIVED")])

    def test_sales_only_fill_up_to_four(self):
        for number in range(BESTSELLER_COUNT + 3):
            cache.clear()  # placing orders is rate limited
            self.sell(self.variant(f"extra{number}", "9.00", stock=5), 1)

        self.assertEqual(len(self.shop()[1]), BESTSELLER_MIN_SHOWN)

    def test_four_or_more_picks_are_all_shown(self):
        variants = [self.variant(f"pick{n}", "9.00", stock=5) for n in range(BESTSELLER_COUNT)]
        self.admin_put(product_ids=[v.product_id for v in variants[:6]])

        self.assertEqual(len(self.shop()[1]), 6)

    def test_bad_picks_are_rejected(self):
        other_store_product = Product.objects.create(
            client=self.other_store, category=self.category.__class__.objects.create(client=self.other_store, name="O", slug="o"),
            name="Theirs", slug="theirs", status="ACTIVE",
        )
        draft = Product.objects.create(client=self.store, category=self.category, name="Draft", slug="draft")

        self.assertEqual(self.admin_put(product_ids=[other_store_product.id]).status_code, 400)
        self.assertEqual(self.admin_put(product_ids=[draft.id]).status_code, 400)
        self.assertEqual(self.admin_put(product_ids=[self.cap.product_id] * 2).status_code, 400)
        self.assertEqual(self.admin_put(product_ids=list(range(1, BESTSELLER_COUNT + 2))).status_code, 400)
        self.assertEqual(self.admin_put(placement="MIDDLE").status_code, 400)
        self.assertFalse(Product.objects.exclude(bestseller_position=None).exists())

    def test_settings_are_per_store_and_admin_only(self):
        self.admin_put(enabled=False)
        self.assertFalse(StorefrontSettings.objects.get(client=self.store).bestsellers_enabled)
        self.assertFalse(StorefrontSettings.objects.filter(client=self.other_store).exists())

        self.client.credentials()
        self.assertEqual(self.client.get(reverse("admin-bestsellers")).status_code, 401)
        self.as_customer()
        self.assertEqual(self.client.put(reverse("admin-bestsellers"), {}, format="json").status_code, 401)
