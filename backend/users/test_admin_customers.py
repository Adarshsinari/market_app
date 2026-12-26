from django.urls import reverse

from clients.models import Client
from orders.test_api import ADDRESS, OrderAPITestCase
from users.models import Address, User


class AdminCustomerTests(OrderAPITestCase):

    def setUp(self):
        super().setUp()
        self.other_store_user = User.objects.create(
            client=Client.objects.get(id=2), email="alien@example.com", status="ACTIVE"
        )
        self.as_admin()

    def listing(self, **params):
        return self.client.get(reverse("admin-customers"), params)

    def test_list_has_order_totals_and_stays_in_the_store(self):
        order = self.make_order((self.shirt, 1), user=self.user)
        self.make_order((self.shirt, 2), user=self.user)
        self.as_admin()
        self.client.post(reverse("admin-order-status", args=[order["number"]]), {"status": "CANCELLED"}, format="json")

        with self.assertNumQueries(5):  # tenant, sign in, count, page, totals
            response = self.listing()

        rows = {row["email"]: row for row in response.data["data"]}
        self.assertEqual(response.data["count"], 2)
        self.assertNotIn("alien@example.com", rows)
        self.assertEqual(rows["asha@example.com"]["orders"], 2)
        self.assertEqual(rows["asha@example.com"]["spent"], "200.00")  # the cancelled order is not spend
        self.assertEqual(rows["ben@example.com"]["orders"], 0)
        self.assertEqual(rows["ben@example.com"]["spent"], "0")

    def test_search_filter_and_paging(self):
        self.assertEqual([r["email"] for r in self.listing(q="ASHA").data["data"]], ["asha@example.com"])
        User.objects.filter(id=self.user.id).update(status="INACTIVE")
        self.assertEqual([r["email"] for r in self.listing(status="INACTIVE").data["data"]], ["asha@example.com"])
        page = self.listing(limit=1)
        self.assertEqual((len(page.data["data"]), page.data["count"]), (1, 2))

    def test_detail_has_addresses_and_recent_orders(self):
        self.make_order((self.shirt, 1), user=self.user)
        Address.objects.create(
            client=self.store, user=self.user, name="Asha", phone="9876543210", line1="12 MG Road",
            city="Pune", state="Maharashtra", pincode="411001", is_default=True,
        )

        data = self.client.get(reverse("admin-customer", args=[self.user.id])).data["data"]

        self.assertEqual(data["email"], "asha@example.com")
        self.assertEqual(data["orders"], 1)
        self.assertEqual(data["addresses"][0]["city"], "Pune")
        self.assertEqual(len(data["recent_orders"]), 1)
        self.assertEqual(data["recent_orders"][0]["customer_email"], "asha@example.com")

    def test_another_stores_customer_is_404(self):
        response = self.client.get(reverse("admin-customer", args=[self.other_store_user.id]))

        self.assertEqual(response.status_code, 404)

    def test_customers_and_anonymous_are_rejected(self):
        self.client.credentials()
        self.assertEqual(self.listing().status_code, 401)
        self.as_customer()
        self.assertEqual(self.listing().status_code, 401)
