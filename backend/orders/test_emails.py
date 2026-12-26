from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import SimpleTestCase, TestCase
from rest_framework.exceptions import ValidationError

from users.models import User

from .emails import format_rupees
from .models import Order
from .services import OrderService
from .tests import SHIPPING, OrderFixtures


class FormatRupeesTests(SimpleTestCase):

    def test_indian_grouping(self):
        for amount, expected in (
            (0, "₹0.00"),
            ("80.5", "₹80.50"),
            (999, "₹999.00"),
            ("1499.00", "₹1,499.00"),
            (Decimal("150000"), "₹1,50,000.00"),
            ("12345678.5", "₹1,23,45,678.50"),
            ("100000", "₹1,00,000.00"),
        ):
            self.assertEqual(format_rupees(amount), expected, amount)


class OrderEmailTests(OrderFixtures, TestCase):

    def setUp(self):
        super().setUp()
        self.shirt = self.variant("shirt", "1250.50", stock=10, size="M")

    def place(self, *lines, **kwargs):
        with self.captureOnCommitCallbacks(execute=True):
            return super().place(*lines, **kwargs)

    def test_placing_an_order_emails_the_customer(self):
        order = self.place((self.shirt, 2))

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["asha@example.com"])
        self.assertEqual(email.subject, f"Your order {order.reference} has been placed")
        for expected in (
            "ORD-1001",
            "Shirt (size: M) x 2  ₹2,501.00",
            "Total: ₹2,501.00 (cash on delivery)",
            "Asha Rao",
            "12 MG Road",
            "Pune, Maharashtra 411001",
            "Phone: +919876543210",
            "Store 1",
        ):
            self.assertIn(expected, email.body)

    def test_cancelling_emails_the_customer_whoever_cancels(self):
        mine = self.place((self.shirt, 1))
        theirs = self.place((self.shirt, 1))
        mail.outbox.clear()

        with self.captureOnCommitCallbacks(execute=True):
            OrderService.cancel(self.store, mine.number, self.user)
            OrderService.cancel(self.store, theirs.number)

        self.assertEqual(
            [m.subject for m in mail.outbox],
            [f"Your order {mine.reference} has been cancelled", f"Your order {theirs.reference} has been cancelled"],
        )
        self.assertIn("has been cancelled", mail.outbox[0].body)
        self.assertEqual({m.to[0] for m in mail.outbox}, {"asha@example.com"})

    def test_nothing_is_sent_unless_the_change_is_saved(self):
        with self.captureOnCommitCallbacks(execute=True), self.assertRaises(ValidationError):
            self.place((self.shirt, 99))

        self.assertEqual(mail.outbox, [])

        # Moving an order along sends nothing.
        order = self.place((self.shirt, 1))
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            OrderService.advance(self.store, order.number, "CONFIRMED")
            OrderService.mark_paid(self.store, order.number)

        self.assertEqual(mail.outbox, [])

    def test_customers_without_an_email_are_skipped(self):
        phone_only = User.objects.create(
            client=self.store, email=None, phone_number="9876500000", status="ACTIVE",
        )

        order = self.place((self.shirt, 1), user=phone_only)

        self.assertEqual(order.status, "PLACED")
        self.assertEqual(mail.outbox, [])

    def test_a_mail_failure_never_fails_the_order(self):
        with mock.patch("orders.emails.send_mail", side_effect=OSError("mail server down")):
            with self.assertLogs("orders.emails", level="ERROR"):
                order = self.place((self.shirt, 3))

            with self.assertLogs("orders.emails", level="ERROR"), self.captureOnCommitCallbacks(execute=True):
                cancelled = OrderService.cancel(self.store, order.number, self.user)

        self.assertEqual(cancelled.status, "CANCELLED")
        self.assertEqual(Order.objects.get().status, "CANCELLED")
        self.shirt.refresh_from_db()
        self.assertEqual(self.shirt.stock_quantity, 10)
