import shutil
import tempfile
from io import StringIO

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from clients.models import Client
from orders.models import Order
from users.models import User

from storefront.models import Banner

from .models import Category, Product, ProductImage

MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class SeedDemoDataTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.store = Client.objects.create(
            id=1, name="S1", email="s1@example.com", domain="testserver", status="ACTIVE"
        )
        self.other = Client.objects.create(
            id=2, name="S2", email="s2@example.com", domain="s2.example.com", status="ACTIVE"
        )

    def seed(self, *args):
        call_command("seed_demo_data", "--client", "1", *args, stdout=StringIO())

    def test_fills_one_store_and_a_second_run_adds_nothing(self):
        self.seed()

        counts = (
            Category.objects.count(), Product.objects.count(), ProductImage.objects.count(),
            Banner.objects.count(), User.objects.count(), Order.objects.count(),
        )
        self.assertGreater(Product.objects.filter(client=self.store, status="ACTIVE").count(), 15)
        self.assertEqual(Category.objects.filter(client=self.store, parent=None).exclude(image="").count(), 5)
        self.assertEqual(Order.objects.filter(status="CANCELLED").count(), 1)
        for model in (Category, Product, Banner, User, Order):
            self.assertFalse(model.objects.filter(client=self.other).exists())

        self.seed()

        self.assertEqual(counts, (
            Category.objects.count(), Product.objects.count(), ProductImage.objects.count(),
            Banner.objects.count(), User.objects.count(), Order.objects.count(),
        ))

    def test_can_skip_orders_and_needs_a_real_client(self):
        self.seed("--no-orders")

        self.assertFalse(Order.objects.exists())
        with self.assertRaises(CommandError):
            call_command("seed_demo_data", "--client", "99", stdout=StringIO())
