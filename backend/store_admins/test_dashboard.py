from django.urls import reverse

from catalog.models import ProductVariant
from clients.models import Client
from orders.test_api import OrderAPITestCase
from store_admins.models import StoreAdmin
from users.models import User


class DashboardTests(OrderAPITestCase):

    def dashboard(self):
        return self.client.get(reverse("admin-dashboard"))

    def test_admin_numbers(self):
        low = self.variant("low", "50.00", stock=2)
        first = self.make_order((self.shirt, 1))
        self.make_order((self.shirt, 2), (low, 1))
        cancelled = self.make_order((self.shirt, 1))
        self.as_admin()
        self.client.post(reverse("admin-order-status", args=[cancelled["number"]]), {"status": "CANCELLED"}, format="json")
        self.client.post(reverse("admin-order-status", args=[first["number"]]), {"status": "CONFIRMED"}, format="json")

        data = self.dashboard().data["data"]

        self.assertEqual(data["role"], "ADMIN")
        self.assertEqual(data["products"], 2)
        self.assertEqual(data["customers"], 2)
        self.assertEqual(data["low_stock"], 2)  # the shirt has 2 left and "low" has 1
        self.assertEqual(data["orders"], {"PLACED": 1, "CONFIRMED": 1, "SHIPPED": 0, "DELIVERED": 0, "CANCELLED": 1})
        self.assertEqual(data["orders_total"], 3)
        self.assertEqual(data["sales"], "350.00")  # 100 + (200 + 50); the cancelled one is not counted
        self.assertEqual(len(data["recent_orders"]), 3)
        self.assertEqual(data["recent_orders"][0]["number"], max(o["number"] for o in data["recent_orders"]))

    def test_admin_sees_only_their_store(self):
        self.make_order((self.shirt, 1))
        other = Client.objects.get(id=2)
        User.objects.create(client=other, email="z@example.com", status="ACTIVE")
        self.as_admin()

        data = self.dashboard().data["data"]

        self.assertEqual(data["customers"], 2)
        self.assertEqual(data["orders_total"], 1)

    def test_admin_queries_stay_few(self):
        self.as_admin()

        with self.assertNumQueries(7):  # tenant, sign in, then 5 reads
            self.assertEqual(self.dashboard().status_code, 200)

    def test_inactive_variants_are_not_low_stock(self):
        self.variant("gone", "10.00", stock=0, status=ProductVariant.Status.INACTIVE)
        self.as_admin()

        # Only the shirt (5 in stock) counts; the inactive one with 0 does not.
        self.assertEqual(self.dashboard().data["data"]["low_stock"], 1)

    def test_super_user_numbers(self):
        root = StoreAdmin.objects.create(
            client=self.store, email="root@example.com", name="Root",
            role=StoreAdmin.Role.SUPER_USER, status=StoreAdmin.Status.ACTIVE,
        )
        Client.objects.filter(id=2).update(status=Client.Status.INACTIVE)
        self.make_order((self.shirt, 1))
        self.sign_in(root, "store_admin_id")

        data = self.dashboard().data["data"]

        self.assertEqual(data["role"], "SUPER_USER")
        self.assertEqual(data["clients"], {"active": 1, "inactive": 1})
        self.assertEqual((data["products"], data["orders"], data["customers"]), (1, 1, 2))
        self.assertEqual([c["id"] for c in data["recent_clients"]], [2, 1])
        self.assertNotIn("recent_orders", data)

    def test_customers_and_anonymous_are_rejected(self):
        self.assertEqual(self.dashboard().status_code, 401)
        self.as_customer()
        self.assertEqual(self.dashboard().status_code, 401)  # a customer token is not an admin's
