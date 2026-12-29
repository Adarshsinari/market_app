from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.models import Category, Product, ProductImage, ProductVariant
from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService
from users.models import User

from .models import Order
from .services import MAX_QUANTITY

ADDRESS = {
    "shipping_name": "Asha Rao",
    "shipping_phone": "9876543210",
    "shipping_address_line1": "12 MG Road",
    "shipping_city": "Pune",
    "shipping_state": "Maharashtra",
    "shipping_pincode": "411001",
}


class OrderAPITestCase(APITestCase):

    def setUp(self):
        cache.clear()  # resets rate limit counters
        # TenantMiddleware currently resolves every request to Client id=1.
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)
        self.user = User.objects.create(client=self.store, email="asha@example.com", status="ACTIVE")
        self.other_user = User.objects.create(client=self.store, email="ben@example.com", status="ACTIVE")
        self.admin = StoreAdmin.objects.create(
            client=self.store, email="staff@example.com", name="Staff",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )
        self.category = Category.objects.create(client=self.store, name="Shirts", slug="shirts")
        self.shirt = self.variant("shirt", "100.00", stock=5)

    def make_store(self, number):
        return Client.objects.create(
            id=number, name=f"Store {number}", email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com", status=Client.Status.ACTIVE,
        )

    def variant(self, slug, price, stock=5, **fields):
        product = Product.objects.create(
            client=self.store, category=self.category, name=slug.title(), slug=slug, status="ACTIVE",
        )
        return ProductVariant.objects.create(
            client=self.store, product=product, sku=f"{slug}-1", price=price,
            stock_quantity=stock, **fields,
        )

    def sign_in(self, account, claim="user_id"):
        token = JWTService.generate_access_token(account, claim)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def as_customer(self, user=None):
        self.sign_in(user or self.user)

    def as_admin(self):
        self.sign_in(self.admin, "store_admin_id")

    def place(self, *lines, **extra):
        items = [{"variant_id": v.id, "quantity": q} for v, q in lines]
        return self.client.post(
            reverse("store-orders"), {"items": items, **ADDRESS, **extra}, format="json"
        )

    def make_order(self, *lines, user=None, **extra):
        previous = self.client._credentials.copy()
        self.as_customer(user)
        response = self.place(*lines, **extra)
        self.assertEqual(response.status_code, 201, response.data)
        self.client.credentials(**previous)
        return response.data["data"]


class CustomerOrderAPITests(OrderAPITestCase):

    def test_place_an_order(self):
        self.as_customer()
        cap = self.variant("cap", "20.50", stock=2)

        response = self.place((self.shirt, 2), (cap, 1), note="Ring the bell")

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual((data["number"], data["reference"]), (1001, "ORD-1001"))
        self.assertEqual((data["status"], data["payment_status"], data["payment_method"]), ("PLACED", "UNPAID", "COD"))
        self.assertEqual((data["subtotal"], data["total"]), ("220.50", "220.50"))
        self.assertEqual(data["shipping_city"], "Pune")
        self.assertEqual(data["note"], "Ring the bell")
        self.assertEqual([(i["sku"], i["quantity"], i["line_total"]) for i in data["items"]],
                         [("shirt-1", 2, "200.00"), ("cap-1", 1, "20.50")])

        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 3)

    def test_items_keep_the_picture_shown_at_purchase(self):
        ProductImage.objects.create(client=self.store, product=self.shirt.product, image="products/a.jpg", sort_order=0)
        mine = ProductImage.objects.create(
            client=self.store, product=self.shirt.product, variant=self.shirt,
            image="products/mine.jpg", sort_order=1,
        )
        plain = self.variant("plain", "5.00")  # a product without any picture

        order = self.make_order((self.shirt, 1), (plain, 1))
        # Hiding or replacing the picture later does not change the order.
        ProductImage.objects.update(status=ProductImage.Status.INACTIVE)

        self.as_customer()
        detail = self.client.get(reverse("store-order", args=[order["number"]])).data["data"]
        listing = self.client.get(reverse("store-orders")).data["data"]

        self.assertEqual([i["image"] for i in detail["items"]], [mine.image.url, None])
        self.assertEqual(listing[0]["thumbnails"], [mine.image.url])

    def test_prices_sent_by_the_browser_are_ignored(self):
        self.as_customer()

        response = self.client.post(
            reverse("store-orders"),
            {"items": [{"variant_id": self.shirt.id, "quantity": 1, "price": "1.00", "unit_price": "1.00"}],
             "total": "1.00", **ADDRESS},
            format="json",
        )

        self.assertEqual(response.data["data"]["total"], "100.00")

    def test_must_be_signed_in_as_a_customer(self):
        self.assertEqual(self.place((self.shirt, 1)).status_code, 401)
        self.assertEqual(self.client.get(reverse("store-orders")).status_code, 401)

        self.as_admin()
        self.assertEqual(self.place((self.shirt, 1)).status_code, 401)
        self.assertFalse(Order.objects.exists())

    def test_bad_input_is_rejected(self):
        self.as_customer()
        url = reverse("store-orders")

        for body in (
            {**ADDRESS},
            {**ADDRESS, "items": []},
            {**ADDRESS, "items": [{"variant_id": self.shirt.id, "quantity": 0}]},
            {**ADDRESS, "items": [{"variant_id": "x", "quantity": 1}]},
            {"items": [{"variant_id": self.shirt.id, "quantity": 1}]},
        ):
            self.assertEqual(self.client.post(url, body, format="json").status_code, 400, body)

        for field, value in (("shipping_pincode", "12345"), ("shipping_phone", "call me"), ("shipping_city", "")):
            response = self.place((self.shirt, 1), **{field: value})
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.data)

        self.assertFalse(Order.objects.exists())

    def test_stock_problems_are_reported_by_line(self):
        self.as_customer()

        response = self.place((self.shirt, 9))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["items"]["0"]["quantity"][0], "Only 5 left.")
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 5)

    def test_placing_orders_is_rate_limited(self):
        self.as_customer()
        statuses = [self.place((self.shirt, 100)).status_code for _ in range(12)]

        self.assertEqual(statuses[:10], [400] * 10)
        self.assertEqual(statuses[10:], [429, 429])

    def test_customers_only_see_their_own_orders(self):
        mine = self.make_order((self.shirt, 1))
        theirs = self.make_order((self.shirt, 1), user=self.other_user)

        self.as_customer()
        listing = self.client.get(reverse("store-orders")).data

        self.assertEqual([o["number"] for o in listing["data"]], [mine["number"]])
        self.assertEqual(listing["count"], 1)
        self.assertEqual(set(listing["data"][0]),
                         {"number", "reference", "status", "payment_status", "total", "item_count", "thumbnails", "created_at"})
        self.assertEqual(self.client.get(reverse("store-order", args=[mine["number"]])).status_code, 200)
        self.assertEqual(self.client.get(reverse("store-order", args=[theirs["number"]])).status_code, 404)
        self.assertEqual(self.client.post(reverse("store-order-cancel", args=[theirs["number"]])).status_code, 404)

    def test_cancel(self):
        order = self.make_order((self.shirt, 3))
        self.as_customer()
        url = reverse("store-order-cancel", args=[order["number"]])

        response = self.client.post(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["status"], "CANCELLED")
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 5)
        self.assertEqual(self.client.post(url).status_code, 400)

    def test_cancel_is_refused_once_shipped(self):
        order = self.make_order((self.shirt, 1))
        Order.objects.filter(number=order["number"]).update(status="SHIPPED")

        self.as_customer()
        response = self.client.post(reverse("store-order-cancel", args=[order["number"]]))

        self.assertEqual(response.status_code, 400)
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 4)


class CartCheckAPITests(OrderAPITestCase):

    def check(self, *lines):
        return self.client.post(
            reverse("store-cart-check"),
            {"items": [{"variant_id": v if isinstance(v, int) else v.id, "quantity": q} for v, q in lines]},
            format="json",
        )

    def test_is_public_and_returns_current_details(self):
        self.shirt.options = {"size": "M"}
        self.shirt.compare_at_price = "150.00"
        self.shirt.save()
        ProductImage.objects.create(client=self.store, product=self.shirt.product, image="products/a.jpg", sort_order=0)
        mine = ProductImage.objects.create(
            client=self.store, product=self.shirt.product, variant=self.shirt,
            image="products/mine.jpg", sort_order=1,
        )

        response = self.check((self.shirt, 2))

        self.assertEqual(response.status_code, 200)
        line = response.data["data"][0]
        self.assertEqual(
            line,
            {
                "variant_id": self.shirt.id, "available": True, "product_name": "Shirt",
                "product_slug": "shirt", "sku": "shirt-1", "options": {"size": "M"},
                "price": "100.00", "compare_at_price": "150.00",
                "image": mine.image.url, "max_quantity": 5,
            },
        )

    def test_max_quantity_is_capped(self):
        self.shirt.stock_quantity = 500
        self.shirt.save()

        self.assertEqual(self.check((self.shirt, 1)).data["data"][0]["max_quantity"], MAX_QUANTITY)

    def test_unavailable_lines_are_flagged(self):
        draft = self.variant("draft", "1.00")
        draft.product.status = "DRAFT"
        draft.product.save()
        gone = self.variant("gone", "1.00", status="INACTIVE")

        lines = self.check((draft, 1), (gone, 1), (999999, 1), (self.shirt, 1)).data["data"]

        self.assertEqual([line["available"] for line in lines], [False, False, False, True])
        self.assertEqual(set(lines[0]), {"variant_id", "available"})

    def test_bad_input_is_rejected(self):
        for body in ({}, {"items": []}, {"items": [{"variant_id": 1}]}):
            self.assertEqual(self.client.post(reverse("store-cart-check"), body, format="json").status_code, 400)

    def test_uses_a_fixed_number_of_queries(self):
        variants = [self.variant(f"v{n}", "5.00") for n in range(5)]

        with self.assertNumQueries(4):
            self.check(*[(v, 1) for v in variants])


class AdminOrderAPITests(OrderAPITestCase):

    def setUp(self):
        super().setUp()
        self.first = self.make_order((self.shirt, 1))
        self.second = self.make_order((self.shirt, 2), user=self.other_user)
        self.as_admin()

    def status(self, number, status):
        return self.client.post(reverse("admin-order-status", args=[number]), {"status": status}, format="json")

    def test_list_and_filters(self):
        self.status(self.first["number"], "CONFIRMED")

        def numbers(**params):
            response = self.client.get(reverse("admin-orders"), params)
            self.assertEqual(response.status_code, 200, response.data)
            return [o["number"] for o in response.data["data"]]

        self.assertEqual(numbers(), [1002, 1001])
        self.assertEqual(numbers(status="CONFIRMED"), [1001])
        self.assertEqual(numbers(q="ben@"), [1002])
        self.assertEqual(numbers(q="ORD-1001"), [1001])
        self.assertEqual(self.client.get(reverse("admin-orders"), {"status": "x"}).status_code, 400)

        row = self.client.get(reverse("admin-orders")).data["data"][0]
        self.assertEqual((row["customer_email"], row["item_count"]), ("ben@example.com", 2))

    def test_detail_includes_the_customer(self):
        data = self.client.get(reverse("admin-order", args=[1001])).data["data"]

        self.assertEqual(data["customer"]["email"], "asha@example.com")
        self.assertEqual(data["items"][0]["sku"], "shirt-1")

    def test_moving_an_order_along(self):
        for status in ("CONFIRMED", "SHIPPED", "DELIVERED"):
            response = self.status(1001, status)
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["data"]["status"], status)

        self.assertEqual(self.status(1001, "CONFIRMED").status_code, 400)
        self.assertEqual(self.status(1001, "CANCELLED").status_code, 400)
        self.assertEqual(self.status(1001, "BOGUS").status_code, 400)
        self.assertEqual(self.status(1002, "SHIPPED").status_code, 400)

    def test_cancelling_returns_stock(self):
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 2)

        response = self.status(1002, "CANCELLED")

        self.assertEqual(response.data["data"]["status"], "CANCELLED")
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 4)

    def test_mark_paid(self):
        url = reverse("admin-order-paid", args=[1001])

        response = self.client.post(url)

        self.assertEqual(response.data["data"]["payment_status"], "PAID")
        self.assertIsNotNone(response.data["data"]["paid_at"])
        self.assertEqual(self.client.post(url).status_code, 400)

    def test_other_stores_orders_are_unreachable(self):
        stranger = User.objects.create(client=self.other_store, email="s@example.com", status="ACTIVE")
        Order.objects.create(
            client=self.other_store, user=stranger, number=5000, subtotal=1, total=1,
            shipping_address={
                "name": "X", "phone": "9876543210", "line1": "Y", "line2": "",
                "city": "Z", "state": "W", "pincode": "123456",
            },
        )

        self.assertEqual(self.client.get(reverse("admin-order", args=[5000])).status_code, 404)
        self.assertEqual(self.status(5000, "CONFIRMED").status_code, 404)
        self.assertEqual(self.client.post(reverse("admin-order-paid", args=[5000])).status_code, 404)
        self.assertNotIn(5000, [o["number"] for o in self.client.get(reverse("admin-orders")).data["data"]])

    def test_anonymous_and_customers_are_rejected(self):
        for login in (None, self.user):
            self.client.credentials()
            if login:
                self.as_customer(login)

            for response in (
                self.client.get(reverse("admin-orders")),
                self.client.get(reverse("admin-order", args=[1001])),
                self.status(1001, "CONFIRMED"),
                self.client.post(reverse("admin-order-paid", args=[1001])),
            ):
                self.assertEqual(response.status_code, 401)

        self.assertEqual(Order.objects.get(number=1001).status, "PLACED")
