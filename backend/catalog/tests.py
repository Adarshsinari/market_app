from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import RestrictedError
from django.test import TestCase

from clients.models import Client

from .models import Category, Product, ProductImage, ProductVariant


class CatalogTestCase(TestCase):

    def setUp(self):
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def make_category(self, slug, parent=None, store=None):
        return Category.objects.create(
            client=store or self.store, parent=parent, name=slug, slug=slug,
        )

    def make_product(self, category, slug="shirt"):
        return Product.objects.create(
            client=category.client, category=category, name=slug, slug=slug,
        )

    def make_variant(self, product, sku="SKU-1", **fields):
        fields.setdefault("price", 100)
        return ProductVariant.objects.create(
            client=product.client, product=product, sku=sku, **fields,
        )

    def assert_db_rejects(self, create):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create()


class CategoryTests(CatalogTestCase):

    def test_slug_is_unique_per_store(self):
        self.make_category("men")
        self.make_category("men", store=self.other_store)
        self.assert_db_rejects(lambda: self.make_category("men"))

    def test_cannot_be_its_own_parent(self):
        men = self.make_category("men")
        self.assert_db_rejects(
            lambda: Category.objects.filter(id=men.id).update(parent=men)
        )

    def test_three_levels_are_allowed(self):
        men = self.make_category("men")
        footwear = self.make_category("footwear", parent=men)
        sneakers = Category(
            client=self.store, parent=footwear, name="Sneakers", slug="sneakers",
        )
        sneakers.full_clean()

    def test_fourth_level_is_rejected(self):
        parent = None
        for slug in ("one", "two", "three"):
            parent = self.make_category(slug, parent=parent)

        four = Category(client=self.store, parent=parent, name="4", slug="four")

        with self.assertRaises(ValidationError):
            four.full_clean()

    def test_moving_a_subtree_cannot_exceed_depth(self):
        men = self.make_category("men")
        footwear = self.make_category("footwear", parent=men)
        sale = self.make_category("sale")
        self.make_category("deals", parent=self.make_category("weekly", parent=sale))

        sale.parent = footwear

        with self.assertRaises(ValidationError):
            sale.full_clean()

    def test_loop_is_rejected(self):
        men = self.make_category("men")
        footwear = self.make_category("footwear", parent=men)

        men.parent = footwear

        with self.assertRaises(ValidationError):
            men.full_clean()

    def test_parent_from_another_store_is_rejected(self):
        parent = self.make_category("men", store=self.other_store)
        child = Category(client=self.store, parent=parent, name="x", slug="x")

        with self.assertRaises(ValidationError):
            child.full_clean()

    def test_delete_is_blocked_by_subcategory_or_product(self):
        men = self.make_category("men")
        shirts = self.make_category("shirts", parent=men)

        with self.assertRaises(RestrictedError):
            men.delete()

        self.make_product(shirts)

        with self.assertRaises(RestrictedError):
            shirts.delete()


class ProductTests(CatalogTestCase):

    def setUp(self):
        super().setUp()
        self.product = self.make_product(self.make_category("men"))

    def test_new_product_is_a_draft(self):
        self.assertEqual(self.product.status, Product.Status.DRAFT)

    def test_slug_is_unique_per_store(self):
        self.assert_db_rejects(lambda: self.make_product(self.product.category))

    def test_category_from_another_store_is_rejected(self):
        self.product.category = self.make_category("x", store=self.other_store)

        with self.assertRaises(ValidationError):
            self.product.full_clean()

    def test_sku_is_unique_per_store(self):
        self.make_variant(self.product, options={"size": "M"})
        self.assert_db_rejects(
            lambda: self.make_variant(self.product, options={"size": "L"})
        )

    def test_same_options_only_once_per_product(self):
        self.make_variant(self.product, options={"size": "M", "color": "Blue"})
        self.assert_db_rejects(lambda: self.make_variant(
            self.product, "SKU-2", options={"color": "Blue", "size": "M"},
        ))

    def test_prices_and_stock_cannot_be_negative(self):
        for field in ("price", "compare_at_price", "stock_quantity"):
            with self.subTest(field=field):
                self.assert_db_rejects(
                    lambda: self.make_variant(self.product, **{field: -1})
                )

    def test_image_variant_must_belong_to_the_product(self):
        other = self.make_product(self.product.category, slug="cap")
        image = ProductImage(
            client=self.store,
            product=self.product,
            variant=self.make_variant(other),
            image="products/a.jpg",
        )

        with self.assertRaises(ValidationError):
            image.full_clean()

    def test_deleting_a_product_removes_variants_and_images(self):
        ProductImage.objects.create(
            client=self.store,
            product=self.product,
            variant=self.make_variant(self.product),
            image="products/a.jpg",
        )

        self.product.delete()

        self.assertFalse(ProductVariant.objects.exists())
        self.assertFalse(ProductImage.objects.exists())

    def test_deleting_a_store_removes_its_catalog(self):
        self.make_category("shirts", parent=self.product.category)
        self.make_variant(self.product)

        self.store.delete()

        self.assertFalse(Category.objects.exists())
        self.assertFalse(Product.objects.exists())
