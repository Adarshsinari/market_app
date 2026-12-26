from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService
from users.models import User

from .models import Category, Product


class CategoryAPITests(APITestCase):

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

    def create(self, **data):
        return self.client.post(reverse("admin-categories"), data, format="json")

    def make(self, name, **data):
        response = self.create(name=name, **data)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def detail(self, category_id):
        return reverse("admin-category", args=[category_id])

    def patch(self, category_id, **data):
        return self.client.patch(self.detail(category_id), data, format="json")

    def make_foreign(self):
        return Category.objects.create(
            client=self.other_store, name="Foreign", slug="foreign",
        )

    def test_create_uses_defaults_and_the_admins_store(self):
        data = self.make("Men's Shoes")

        self.assertEqual(data["slug"], "mens-shoes")
        self.assertEqual(data["status"], "ACTIVE")
        self.assertIsNone(data["parent_id"])
        self.assertEqual(Category.objects.get().client, self.store)

    def test_tree_is_nested_ordered_and_includes_inactive(self):
        men = self.make("Men", sort_order=2)
        self.make("Women", sort_order=1, status="INACTIVE")
        self.make("Shoes", parent_id=men["id"])
        self.make_foreign()

        tree = self.client.get(reverse("admin-categories")).data["data"]

        self.assertEqual([c["name"] for c in tree], ["Women", "Men"])
        self.assertEqual([c["name"] for c in tree[1]["children"]], ["Shoes"])

    def test_generated_slugs_are_numbered(self):
        slugs = [self.make("Shoes")["slug"] for _ in range(3)]
        self.assertEqual(slugs, ["shoes", "shoes-2", "shoes-3"])

    def test_long_and_non_latin_names_get_valid_slugs(self):
        long_slugs = [self.make("a" * 300)["slug"] for _ in range(2)]
        self.assertEqual([len(slug) for slug in long_slugs], [255, 255])
        self.assertNotEqual(*long_slugs)
        self.assertEqual(self.make("जूते")["slug"], "category")

    def test_supplied_duplicate_slug_is_rejected(self):
        self.make("Shoes")
        response = self.create(name="Other", slug="SHOES")

        self.assertEqual(response.status_code, 400)
        self.assertIn("slug", response.data)

    def test_same_slug_is_allowed_in_another_store(self):
        self.make_foreign()
        self.assertEqual(self.make("Foreign")["slug"], "foreign")

    def test_invalid_input_is_rejected(self):
        for data in (
            {},
            {"name": ""},
            {"name": "x", "status": "active"},
            {"name": "x", "sort_order": -1},
            {"name": "x", "slug": "no spaces"},
            {"name": "x", "parent_id": 999},
        ):
            with self.subTest(data):
                self.assertEqual(self.create(**data).status_code, 400)
        self.assertFalse(Category.objects.exists())

    def test_rename_keeps_slug(self):
        shoes = self.make("Shoes")
        response = self.patch(shoes["id"], name="Footwear", status="INACTIVE")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["slug"], "shoes")
        self.assertEqual(response.data["data"]["status"], "INACTIVE")

    def test_keeping_own_slug_is_allowed(self):
        shoes = self.make("Shoes")
        self.assertEqual(self.patch(shoes["id"], slug="shoes").status_code, 200)

    def test_move_and_return_to_top_level(self):
        men = self.make("Men")
        shoes = self.make("Shoes")

        moved = self.patch(shoes["id"], parent_id=men["id"])
        self.assertEqual(moved.data["data"]["parent_id"], men["id"])

        # An unrelated change must not move it.
        renamed = self.patch(shoes["id"], name="Boots")
        self.assertEqual(renamed.data["data"]["parent_id"], men["id"])

        top = self.patch(shoes["id"], parent_id=None)
        self.assertIsNone(top.data["data"]["parent_id"])

    def test_depth_and_loops_are_rejected(self):
        one = self.make("One")
        two = self.make("Two", parent_id=one["id"])
        three = self.make("Three", parent_id=two["id"])

        for response in (
            self.create(name="Four", parent_id=three["id"]),
            self.patch(one["id"], parent_id=one["id"]),
            self.patch(one["id"], parent_id=three["id"]),
        ):
            self.assertEqual(response.status_code, 400)
            self.assertIn("parent_id", response.data)

        self.assertEqual(Category.objects.count(), 3)
        self.assertIsNone(Category.objects.get(id=one["id"]).parent_id)

    def test_delete_only_marks_the_category_and_its_subtree_inactive(self):
        men = self.make("Men")
        shirts = self.make("Shirts", parent_id=men["id"])
        other = self.make("Other")

        response = self.client.delete(self.detail(men["id"]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["status"], "INACTIVE")
        self.assertEqual(Category.objects.count(), 3)
        self.assertEqual(Category.objects.get(id=men["id"]).status, "INACTIVE")
        self.assertEqual(Category.objects.get(id=shirts["id"]).status, "INACTIVE")
        self.assertEqual(Category.objects.get(id=other["id"]).status, "ACTIVE")

    def test_delete_keeps_products_attached(self):
        shirts = self.make("Shirts")
        product = Product.objects.create(
            client=self.store, category_id=shirts["id"], name="T", slug="t",
        )

        self.assertEqual(self.client.delete(self.detail(shirts["id"])).status_code, 200)

        product.refresh_from_db()
        self.assertEqual(product.category_id, shirts["id"])

    def test_another_stores_categories_are_unreachable(self):
        foreign = self.make_foreign()
        mine = self.make("Mine")

        url = self.detail(foreign.id)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.patch(foreign.id, name="Hacked").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(
            self.create(name="x", parent_id=foreign.id).status_code, 400
        )
        self.assertEqual(
            self.patch(mine["id"], parent_id=foreign.id).status_code, 400
        )

        foreign.refresh_from_db()
        self.assertEqual(foreign.name, "Foreign")

    def test_anonymous_and_customers_are_rejected(self):
        category = self.make("Shoes")
        user = User.objects.create(
            client=self.store, email="u@example.com", status=User.Status.ACTIVE,
        )

        for login_as_customer in (False, True):
            self.client.credentials()
            if login_as_customer:
                self.authenticate(user, "user_id")

            for response in (
                self.client.get(reverse("admin-categories")),
                self.create(name="x"),
                self.client.get(self.detail(category["id"])),
                self.patch(category["id"], name="x"),
                self.client.delete(self.detail(category["id"])),
            ):
                self.assertEqual(response.status_code, 401)

        self.assertEqual(Category.objects.get().name, "Shoes")
