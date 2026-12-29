import threading
from decimal import Decimal

from django.db import connection
from django.test import TestCase, TransactionTestCase
from rest_framework.exceptions import NotFound, ValidationError

from catalog.models import Category, Product, ProductVariant
from clients.models import Client
from users.models import User

from .models import Order, OrderItem
from .services import MAX_LINES, MAX_QUANTITY, OrderService

SHIPPING = {
    "shipping_name": "Asha Rao",
    "shipping_phone": "+919876543210",
    "shipping_address_line1": "12 MG Road",
    "shipping_city": "Pune",
    "shipping_state": "Maharashtra",
    "shipping_pincode": "411001",
}


class OrderFixtures:

    def setUp(self):
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)
        self.user = self.make_user(self.store, "asha@example.com")
        self.category = Category.objects.create(client=self.store, name="Shirts", slug="shirts")

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def make_user(self, store, email):
        return User.objects.create(client=store, email=email, status=User.Status.ACTIVE)

    def variant(self, slug="shirt", price="100.00", stock=5, store=None, category=None,
                product_status="ACTIVE", status="ACTIVE", **options):
        store = store or self.store
        product = Product.objects.create(
            client=store,
            category=category or (self.category if store == self.store else Category.objects.get_or_create(
                client=store, slug="c", defaults={"name": "C"})[0]),
            name=slug.title(),
            slug=slug,
            status=product_status,
        )
        return ProductVariant.objects.create(
            client=store, product=product, sku=f"{slug}-1", price=price,
            stock_quantity=stock, status=status, options=options,
        )

    def place(self, *lines, user=None, note="", **extra):
        return OrderService.place(
            self.store,
            user or self.user,
            [{"variant_id": v.id, "quantity": q} for v, q in lines],
            {**SHIPPING, **extra},
            note=note,
        )

    def stock(self, variant):
        variant.refresh_from_db()
        return variant.stock_quantity


class PlaceOrderTests(OrderFixtures, TestCase):

    def test_totals_snapshots_and_stock(self):
        shirt = self.variant("shirt", "100.50", stock=5, size="M")
        cap = self.variant("cap", "20.00", stock=3)

        order = self.place((shirt, 2), (cap, 1), note="Leave at the door")

        self.assertEqual(order.number, 1001)
        self.assertEqual(order.reference, "ORD-1001")
        self.assertEqual((order.status, order.payment_status, order.payment_method), ("PLACED", "UNPAID", "COD"))
        self.assertEqual((order.subtotal, order.total), (Decimal("221.00"), Decimal("221.00")))
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.note, "Leave at the door")
        self.assertEqual(self.stock(shirt), 3)
        self.assertEqual(self.stock(cap), 2)

        item = order.items.get(sku="shirt-1")
        self.assertEqual(
            (item.product_name, item.options, item.unit_price, item.quantity, item.line_total),
            ("Shirt", {"size": "M"}, Decimal("100.50"), 2, Decimal("201.00")),
        )

    def test_numbers_continue_per_store(self):
        shirt = self.variant(stock=10)
        self.place((shirt, 1))
        second = self.place((shirt, 1))

        other_user = self.make_user(self.other_store, "o@example.com")
        other_variant = self.variant("other", store=self.other_store)
        other = OrderService.place(
            self.other_store, other_user,
            [{"variant_id": other_variant.id, "quantity": 1}], SHIPPING,
        )

        self.assertEqual((second.number, other.number), (1002, 1001))

    def test_order_keeps_the_price_it_was_bought_at(self):
        shirt = self.variant(price="100.00")
        order = self.place((shirt, 1))

        shirt.price = Decimal("999.00")
        shirt.save()

        item = OrderService.get(self.store, order.number).items.get()
        self.assertEqual((item.unit_price, order.total), (Decimal("100.00"), Decimal("100.00")))

    def test_the_same_variant_on_two_lines_is_merged(self):
        shirt = self.variant(stock=5)

        order = self.place((shirt, 2), (shirt, 1))

        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.get().quantity, 3)
        self.assertEqual(self.stock(shirt), 2)

    def test_unavailable_items_are_rejected_and_nothing_changes(self):
        good = self.variant("good", stock=5)
        hidden_category = Category.objects.create(
            client=self.store, name="Old", slug="old", status="INACTIVE",
        )
        child_of_hidden = Category.objects.create(
            client=self.store, name="Kid", slug="kid", parent=hidden_category,
        )
        bad = {
            "draft": self.variant("draft", product_status="DRAFT"),
            "archived": self.variant("archived", product_status="ARCHIVED"),
            "inactive-variant": self.variant("iv", status="INACTIVE"),
            "hidden-category": self.variant("hc", category=hidden_category),
            "under-hidden-parent": self.variant("uh", category=child_of_hidden),
            "other-store": self.variant("foreign", store=self.other_store),
        }

        for name, variant in bad.items():
            with self.subTest(name), self.assertRaises(ValidationError) as caught:
                self.place((good, 1), (variant, 1))

            self.assertEqual(
                caught.exception.detail["items"]["1"]["quantity"][0],
                "This item is no longer available.",
            )

        with self.assertRaises(ValidationError):
            OrderService.place(self.store, self.user, [{"variant_id": 99999, "quantity": 1}], SHIPPING)

        self.assertEqual(self.stock(good), 5)
        self.assertFalse(Order.objects.exists())

    def test_stock_limits_are_reported_per_line(self):
        shirt = self.variant("shirt", stock=2)
        sold_out = self.variant("sold", stock=0)

        with self.assertRaises(ValidationError) as caught:
            self.place((shirt, 3), (sold_out, 1))

        items = caught.exception.detail["items"]
        self.assertEqual(items["0"]["quantity"][0], "Only 2 left.")
        self.assertEqual(items["1"]["quantity"][0], "Out of stock.")
        self.assertEqual(self.stock(shirt), 2)
        self.assertFalse(Order.objects.exists())

    def test_quantity_and_line_caps(self):
        shirt = self.variant(stock=1000)

        with self.assertRaises(ValidationError):
            self.place((shirt, MAX_QUANTITY + 1))

        many = [self.variant(f"p{n}", stock=5) for n in range(MAX_LINES + 1)]

        with self.assertRaises(ValidationError):
            self.place(*[(v, 1) for v in many])

        self.assertFalse(Order.objects.exists())

    def test_address_is_stored_as_one_json_value(self):
        order = self.place((self.variant(stock=5), 1), shipping_address_line2="Flat 4")
        order.refresh_from_db()

        self.assertEqual(
            order.shipping_address,
            {
                "name": "Asha Rao", "phone": "+919876543210", "line1": "12 MG Road", "line2": "Flat 4",
                "city": "Pune", "state": "Maharashtra", "pincode": "411001",
            },
        )
        self.assertEqual((order.shipping_city, order.shipping_address_line2), ("Pune", "Flat 4"))

    def test_bad_address_is_rejected_and_stock_is_untouched(self):
        shirt = self.variant(stock=5)

        for field, value in (("shipping_pincode", "12"), ("shipping_phone", "abc"), ("shipping_name", "")):
            with self.subTest(field), self.assertRaises(ValidationError) as caught:
                self.place((shirt, 1), **{field: value})

            self.assertIn(field, caught.exception.detail)

        self.assertEqual(self.stock(shirt), 5)
        self.assertFalse(Order.objects.exists())

    def test_a_customer_of_another_store_cannot_order(self):
        shirt = self.variant()
        stranger = self.make_user(self.other_store, "x@example.com")

        with self.assertRaises(ValidationError):
            self.place((shirt, 1), user=stranger)

        self.assertFalse(Order.objects.exists())


class ReadAndChangeOrderTests(OrderFixtures, TestCase):

    def setUp(self):
        super().setUp()
        self.shirt = self.variant(stock=10)
        self.other_user = self.make_user(self.store, "ben@example.com")

    def test_customers_only_see_their_own_orders(self):
        mine = self.place((self.shirt, 1))
        theirs = self.place((self.shirt, 1), user=self.other_user)

        self.assertEqual(OrderService.get(self.store, mine.number, self.user), mine)
        self.assertEqual([o.id for o in OrderService.list(self.store, self.user)], [mine.id])

        with self.assertRaises(NotFound):
            OrderService.get(self.store, theirs.number, self.user)

        with self.assertRaises(NotFound):
            OrderService.cancel(self.store, theirs.number, self.user)

        with self.assertRaises(NotFound):
            OrderService.get(self.other_store, mine.number)

    def test_store_list_filters(self):
        first = self.place((self.shirt, 1))
        second = self.place((self.shirt, 1), user=self.other_user)
        OrderService.advance(self.store, first.number, "CONFIRMED")

        def numbers(**filters):
            return [o.number for o in OrderService.list(self.store, **filters)]

        self.assertEqual(numbers(), [second.number, first.number])
        self.assertEqual(numbers(status="CONFIRMED"), [first.number])
        self.assertEqual(numbers(q="ORD-1002"), [second.number])
        self.assertEqual(numbers(q="1001"), [first.number])
        self.assertEqual(numbers(q="ben@"), [second.number])
        self.assertEqual(numbers(q="9876543"), [second.number, first.number])
        self.assertEqual(numbers(q="nobody"), [])

    def test_cancel_returns_stock_once(self):
        order = self.place((self.shirt, 4))
        self.assertEqual(self.stock(self.shirt), 6)

        cancelled = OrderService.cancel(self.store, order.number, self.user)

        self.assertEqual(cancelled.status, "CANCELLED")
        self.assertIsNotNone(cancelled.cancelled_at)
        self.assertEqual(self.stock(self.shirt), 10)

        with self.assertRaises(ValidationError):
            OrderService.cancel(self.store, order.number, self.user)

        self.assertEqual(self.stock(self.shirt), 10)

    def test_customers_cannot_cancel_after_shipping_but_the_store_can(self):
        order = self.place((self.shirt, 2))
        OrderService.advance(self.store, order.number, "CONFIRMED")
        OrderService.cancel(self.store, order.number, self.user)  # still allowed

        shipped = self.place((self.shirt, 2))
        OrderService.advance(self.store, shipped.number, "CONFIRMED")
        OrderService.advance(self.store, shipped.number, "SHIPPED")

        with self.assertRaises(ValidationError):
            OrderService.cancel(self.store, shipped.number, self.user)

        OrderService.cancel(self.store, shipped.number)
        self.assertEqual(self.stock(self.shirt), 10)

        delivered = self.place((self.shirt, 1))
        for status in ("CONFIRMED", "SHIPPED", "DELIVERED"):
            OrderService.advance(self.store, delivered.number, status)

        with self.assertRaises(ValidationError):
            OrderService.cancel(self.store, delivered.number)

    def test_cancel_still_works_if_a_variant_was_deleted(self):
        order = self.place((self.shirt, 2))
        OrderItem.objects.filter(order=order).update(variant=None)

        self.assertEqual(OrderService.cancel(self.store, order.number).status, "CANCELLED")

    def test_orders_only_move_forward_one_step(self):
        order = self.place((self.shirt, 1))

        for bad in ("SHIPPED", "DELIVERED", "PLACED", "CANCELLED", "nonsense"):
            with self.subTest(bad), self.assertRaises(ValidationError):
                OrderService.advance(self.store, order.number, bad)

        for status in ("CONFIRMED", "SHIPPED", "DELIVERED"):
            self.assertEqual(OrderService.advance(self.store, order.number, status).status, status)

        with self.assertRaises(ValidationError):
            OrderService.advance(self.store, order.number, "CONFIRMED")

        cancelled = self.place((self.shirt, 1))
        OrderService.cancel(self.store, cancelled.number)

        with self.assertRaises(ValidationError):
            OrderService.advance(self.store, cancelled.number, "CONFIRMED")

    def test_mark_paid(self):
        order = self.place((self.shirt, 1))

        paid = OrderService.mark_paid(self.store, order.number)
        self.assertEqual(paid.payment_status, "PAID")
        self.assertIsNotNone(paid.paid_at)

        with self.assertRaises(ValidationError):
            OrderService.mark_paid(self.store, order.number)

        cancelled = self.place((self.shirt, 1))
        OrderService.cancel(self.store, cancelled.number)

        with self.assertRaises(ValidationError):
            OrderService.mark_paid(self.store, cancelled.number)

        with self.assertRaises(NotFound):
            OrderService.mark_paid(self.other_store, order.number)


class ConcurrentOrderTests(OrderFixtures, TransactionTestCase):

    def test_the_last_item_is_sold_once(self):
        shirt = self.variant(stock=1)
        users = [self.make_user(self.store, f"u{n}@example.com") for n in range(4)]
        outcomes = []

        def buy(user):
            try:
                OrderService.place(
                    self.store, user, [{"variant_id": shirt.id, "quantity": 1}], SHIPPING
                )
                outcomes.append("ok")
            except ValidationError:
                outcomes.append("rejected")
            finally:
                connection.close()

        threads = [threading.Thread(target=buy, args=(user,)) for user in users]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(sorted(outcomes), ["ok", "rejected", "rejected", "rejected"])
        self.assertEqual(self.stock(shirt), 0)
        self.assertEqual(Order.objects.count(), 1)

    def test_parallel_orders_get_different_numbers(self):
        shirt = self.variant(stock=10)
        users = [self.make_user(self.store, f"u{n}@example.com") for n in range(4)]

        def buy(user):
            OrderService.place(
                self.store, user, [{"variant_id": shirt.id, "quantity": 1}], SHIPPING
            )
            connection.close()

        threads = [threading.Thread(target=buy, args=(user,)) for user in users]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        numbers = sorted(Order.objects.values_list("number", flat=True))
        self.assertEqual(numbers, [1001, 1002, 1003, 1004])
        self.assertEqual(self.stock(shirt), 6)
