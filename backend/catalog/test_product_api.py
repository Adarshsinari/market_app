from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService
from users.models import User

from .models import Category, Product, ProductVariant


class ProductAPITests(APITestCase):

    def setUp(self):
        # TenantMiddleware currently resolves every request to Client id=1.
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)
        self.admin = StoreAdmin.objects.create(
            client=self.store,
            email="staff@example.com",
            name="Staff",
            role=StoreAdmin.Role.ADMIN,
            status=StoreAdmin.Status.ACTIVE,
        )
        self.authenticate(self.admin, "store_admin_id")
        self.category = Category.objects.create(
            client=self.store, name="Shoes", slug="shoes",
        )

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def authenticate(self, account, id_claim):
        token = JWTService.generate_access_token(account, id_claim)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def variant(self, sku="SKU-1", **data):
        return {"sku": sku, "price": "10.00", **data}

    def create(self, **data):
        data.setdefault("name", "Runner")
        data.setdefault("category_id", self.category.id)
        data.setdefault("variants", [self.variant()])
        return self.client.post(reverse("admin-products"), data, format="json")

    def make(self, **data):
        response = self.create(**data)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def detail(self, product_id):
        return reverse("admin-product", args=[product_id])

    def patch(self, product_id, **data):
        return self.client.patch(self.detail(product_id), data, format="json")

    def variants_url(self, product_id):
        return reverse("admin-product-variants", args=[product_id])

    def variant_url(self, product_id, variant_id):
        return reverse("admin-product-variant", args=[product_id, variant_id])

    def make_foreign(self):
        category = Category.objects.create(
            client=self.other_store, name="Other", slug="other",
        )
        product = Product.objects.create(
            client=self.other_store, category=category, name="Foreign", slug="foreign",
        )
        variant = ProductVariant.objects.create(
            client=self.other_store, product=product, sku="F-1", price="1.00",
        )
        return category, product, variant

    # Products

    def test_create_uses_defaults_and_the_admins_store(self):
        data = self.make(name="Trail Runner", description="Light")

        self.assertEqual(data["slug"], "trail-runner")
        self.assertEqual(data["status"], "DRAFT")
        self.assertEqual(data["category_id"], self.category.id)
        self.assertEqual(data["attributes"], {})
        self.assertEqual(len(data["variants"]), 1)
        self.assertEqual(data["variants"][0]["status"], "ACTIVE")
        self.assertEqual(data["variants"][0]["stock_quantity"], 0)
        self.assertEqual(data["variants"][0]["options"], {})
        self.assertEqual(Product.objects.get().client, self.store)
        self.assertEqual(ProductVariant.objects.get().client, self.store)

    def test_slug_is_numbered_when_taken_and_stays_on_rename(self):
        one = self.make(name="Runner", variants=[self.variant("A")])
        two = self.make(name="Runner", variants=[self.variant("B")])

        self.assertEqual((one["slug"], two["slug"]), ("runner", "runner-2"))

        renamed = self.patch(one["id"], name="Sprinter").data["data"]
        self.assertEqual(renamed["slug"], "runner")

        self.assertEqual(self.patch(two["id"], slug="runner").status_code, 400)
        self.assertEqual(self.create(slug="runner").status_code, 400)

    def test_a_product_needs_at_least_one_variant(self):
        self.assertEqual(self.create(variants=[]).status_code, 400)

        response = self.client.post(
            reverse("admin-products"),
            {"name": "x", "category_id": self.category.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Product.objects.exists())

    def test_a_bad_variant_rolls_back_the_whole_product(self):
        response = self.create(variants=[
            self.variant("A"),
            self.variant("B", price="-1"),
        ])
        self.assertEqual(response.status_code, 400)

        response = self.create(variants=[
            self.variant("A", options={"size": "M"}),
            self.variant("A", options={"size": "L"}),
        ])
        self.assertEqual(response.status_code, 400)
        self.assertIn("1", response.data["variants"])
        self.assertIn("sku", response.data["variants"]["1"])

        self.assertFalse(Product.objects.exists())
        self.assertFalse(ProductVariant.objects.exists())

    def test_variants_of_one_product_need_different_options(self):
        response = self.create(variants=[self.variant("A"), self.variant("B")])
        self.assertEqual(response.status_code, 400)
        self.assertIn("options", response.data["variants"]["1"])

        self.make(variants=[
            self.variant("A", options={"size": "M"}),
            self.variant("B", options={"size": "L"}),
        ])

    def test_category_must_exist_in_this_store_and_be_active(self):
        foreign_category, _, _ = self.make_foreign()
        inactive = Category.objects.create(
            client=self.store, name="Old", slug="old",
            status=Category.Status.INACTIVE,
        )

        for category_id in (foreign_category.id, inactive.id, 9999):
            response = self.create(category_id=category_id)
            self.assertEqual(response.status_code, 400)
            self.assertIn("category_id", response.data)

        product = self.make()
        self.assertEqual(self.patch(product["id"], category_id=inactive.id).status_code, 400)

        other = Category.objects.create(client=self.store, name="Boots", slug="boots")
        response = self.patch(product["id"], category_id=other.id)
        self.assertEqual(response.data["data"]["category_id"], other.id)

    def test_update_changes_only_the_given_fields(self):
        product = self.make(name="Runner", description="Light")

        response = self.patch(product["id"], attributes={"material": "mesh"})

        data = response.data["data"]
        self.assertEqual(data["attributes"], {"material": "mesh"})
        self.assertEqual(data["description"], "Light")
        self.assertEqual(len(data["variants"]), 1)

    def test_activating_needs_an_active_variant(self):
        product = self.make(variants=[self.variant(status="INACTIVE")])
        self.assertEqual(self.patch(product["id"], status="ACTIVE").status_code, 400)

        self.make(
            name="Other",
            status="ACTIVE",
            variants=[self.variant("B")],
        )
        self.assertEqual(
            self.create(
                name="Third", status="ACTIVE",
                variants=[self.variant("C", status="INACTIVE")],
            ).status_code,
            400,
        )
        self.assertEqual(Product.objects.count(), 2)

    def test_delete_archives_and_keeps_everything(self):
        product = self.make(status="ACTIVE")

        response = self.client.delete(self.detail(product["id"]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["status"], "ARCHIVED")
        self.assertEqual(Product.objects.get().status, "ARCHIVED")
        self.assertEqual(ProductVariant.objects.count(), 1)
        self.assertEqual(self.client.get(self.detail(product["id"])).status_code, 200)

    def test_list_is_paginated_and_filtered(self):
        shoes = self.make(name="Runner", variants=[self.variant("A")])
        boots = Category.objects.create(client=self.store, name="Boots", slug="boots")
        self.make(name="Hiker", category_id=boots.id, variants=[self.variant("B")])
        self.make(
            name="Walker", status="ACTIVE", variants=[self.variant("C")],
        )
        self.make_foreign()

        url = reverse("admin-products")

        everything = self.client.get(url).data
        self.assertEqual(everything["count"], 3)
        self.assertEqual(
            [p["name"] for p in everything["data"]], ["Walker", "Hiker", "Runner"]
        )

        page = self.client.get(url, {"limit": 2}).data
        self.assertEqual(len(page["data"]), 2)
        self.assertIsNotNone(page["next"])

        def names(**params):
            return [p["name"] for p in self.client.get(url, params).data["data"]]

        self.assertEqual(names(status="ACTIVE"), ["Walker"])
        self.assertEqual(names(category_id=boots.id), ["Hiker"])
        self.assertEqual(names(category_id=self.category.id, q="run"), ["Runner"])
        self.assertEqual(names(q="nothing"), [])
        self.assertEqual(self.client.get(url, {"status": "NOPE"}).status_code, 400)
        self.assertEqual(shoes["name"], "Runner")

    def test_list_uses_a_fixed_number_of_queries(self):
        for number in range(5):
            self.make(name=f"P{number}", variants=[self.variant(f"S{number}")])

        with self.assertNumQueries(6):
            self.client.get(reverse("admin-products"))

    # Variants

    def test_add_variant(self):
        product = self.make()

        response = self.client.post(
            self.variants_url(product["id"]),
            self.variant("SKU-2", options={"size": "M"}, stock_quantity=4,
                         compare_at_price="12.50"),
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual(data["options"], {"size": "M"})
        self.assertEqual(data["stock_quantity"], 4)
        self.assertEqual(data["compare_at_price"], "12.50")
        self.assertEqual(len(self.client.get(self.detail(product["id"])).data["data"]["variants"]), 2)

    def test_variant_sku_is_unique_per_store(self):
        product = self.make()
        other = self.make(name="Other", variants=[self.variant("SKU-9")])

        for target, sku in ((product, "SKU-9"), (other, "SKU-1")):
            response = self.client.post(
                self.variants_url(target["id"]),
                self.variant(sku, options={"a": "b"}),
                format="json",
            )
            self.assertEqual(response.status_code, 400)
            self.assertIn("sku", response.data)

        # Another store may reuse a SKU.
        self.make_foreign()
        response = self.client.post(
            self.variants_url(product["id"]),
            self.variant("F-1", options={"a": "b"}),
            format="json",
        )
        self.assertEqual(response.status_code, 201)

    def test_variant_options_must_differ_and_be_simple(self):
        product = self.make(variants=[self.variant("A", options={"size": "M"})])
        url = self.variants_url(product["id"])

        duplicate = self.client.post(
            url, self.variant("B", options={"size": "M"}), format="json"
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("options", duplicate.data)

        for options in ({"size": ["M"]}, {"size": None}, {"size": True}, {" ": "x"}):
            response = self.client.post(
                url, self.variant("C", options=options), format="json"
            )
            self.assertEqual(response.status_code, 400, options)

    def test_variant_numbers_are_checked(self):
        product = self.make()
        url = self.variants_url(product["id"])

        for bad in (
            {"price": "-1"},
            {"price": "abc"},
            {"price": "1.234"},
            {"compare_at_price": "-1"},
            {"stock_quantity": -1},
            {"stock_quantity": 1.5},
        ):
            response = self.client.post(
                url, self.variant("N", options={"x": "y"}, **bad), format="json"
            )
            self.assertEqual(response.status_code, 400, bad)

        self.assertEqual(ProductVariant.objects.count(), 1)

    def test_update_variant(self):
        product = self.make()
        variant_id = product["variants"][0]["id"]

        response = self.client.patch(
            self.variant_url(product["id"], variant_id),
            {"price": "15.00", "stock_quantity": 7, "compare_at_price": None},
            format="json",
        )

        data = response.data["data"]
        self.assertEqual(data["price"], "15.00")
        self.assertEqual(data["stock_quantity"], 7)
        self.assertEqual(data["sku"], "SKU-1")

        same_values = self.client.patch(
            self.variant_url(product["id"], variant_id),
            {"sku": "SKU-1", "options": {}},
            format="json",
        )
        self.assertEqual(same_values.status_code, 200)

    def test_delete_variant_deactivates_it(self):
        product = self.make(variants=[
            self.variant("A", options={"s": "1"}),
            self.variant("B", options={"s": "2"}),
        ])
        first, second = (v["id"] for v in product["variants"])

        response = self.client.delete(self.variant_url(product["id"], first))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["status"], "INACTIVE")
        self.assertEqual(ProductVariant.objects.count(), 2)
        self.assertEqual(ProductVariant.objects.get(id=first).status, "INACTIVE")
        self.assertEqual(ProductVariant.objects.get(id=second).status, "ACTIVE")

    def test_last_active_variant_of_an_active_product_stays_active(self):
        product = self.make(status="ACTIVE")
        variant_id = product["variants"][0]["id"]
        url = self.variant_url(product["id"], variant_id)

        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertEqual(
            self.client.patch(url, {"status": "INACTIVE"}, format="json").status_code,
            400,
        )
        self.assertEqual(ProductVariant.objects.get().status, "ACTIVE")

        # A draft product may have none active.
        self.patch(product["id"], status="DRAFT")
        self.assertEqual(self.client.delete(url).status_code, 200)

    def test_variants_are_scoped_to_their_product(self):
        one = self.make(name="One", variants=[self.variant("A")])
        two = self.make(name="Two", variants=[self.variant("B")])
        variant_of_two = two["variants"][0]["id"]

        url = self.variant_url(one["id"], variant_of_two)

        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"stock_quantity": 1}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)

    # Access

    def test_another_stores_data_is_unreachable(self):
        _, product, variant = self.make_foreign()
        mine = self.make()

        self.assertEqual(self.client.get(self.detail(product.id)).status_code, 404)
        self.assertEqual(self.patch(product.id, name="Hacked").status_code, 404)
        self.assertEqual(self.client.delete(self.detail(product.id)).status_code, 404)
        self.assertEqual(
            self.client.post(
                self.variants_url(product.id),
                self.variant("Z"), format="json",
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(self.variant_url(product.id, variant.id)).status_code, 404
        )
        self.assertEqual(
            self.client.delete(self.variant_url(mine["id"], variant.id)).status_code, 404
        )

        product.refresh_from_db()
        variant.refresh_from_db()
        self.assertEqual(product.name, "Foreign")
        self.assertEqual(variant.status, "ACTIVE")

    def test_anonymous_and_customers_are_rejected(self):
        product = self.make()
        variant_id = product["variants"][0]["id"]
        user = User.objects.create(
            client=self.store, email="u@example.com", status=User.Status.ACTIVE,
        )

        for login_as_customer in (False, True):
            self.client.credentials()
            if login_as_customer:
                self.authenticate(user, "user_id")

            for response in (
                self.client.get(reverse("admin-products")),
                self.create(),
                self.client.get(self.detail(product["id"])),
                self.patch(product["id"], name="x"),
                self.client.delete(self.detail(product["id"])),
                self.client.post(
                    self.variants_url(product["id"]), self.variant("Q"), format="json"
                ),
                self.client.get(self.variant_url(product["id"], variant_id)),
                self.client.delete(self.variant_url(product["id"], variant_id)),
            ):
                self.assertEqual(response.status_code, 401)

        self.assertEqual(Product.objects.get().name, "Runner")
        self.assertEqual(ProductVariant.objects.get().status, "ACTIVE")
