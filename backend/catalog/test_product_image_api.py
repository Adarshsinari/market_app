import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService
from users.models import User

from .models import Category, Product, ProductImage, ProductVariant

MEDIA_ROOT = tempfile.mkdtemp()


def picture(format="PNG", name="photo.png", size=(4, 4)):
    buffer = BytesIO()
    Image.new("RGB", size, "red").save(buffer, format=format)
    return SimpleUploadedFile(name, buffer.getvalue())


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ProductImageAPITests(APITestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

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
        token = JWTService.generate_access_token(self.admin, "store_admin_id")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        category = Category.objects.create(client=self.store, name="Shoes", slug="shoes")
        self.product = Product.objects.create(
            client=self.store, category=category, name="Runner", slug="runner",
        )
        self.variant = ProductVariant.objects.create(
            client=self.store, product=self.product, sku="A", price="1.00",
        )

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def upload(self, file=None, product=None, **data):
        product = product or self.product
        return self.client.post(
            reverse("admin-product-images", args=[product.id]),
            {"image": file or picture(), **data},
            format="multipart",
        )

    def make(self, **data):
        response = self.upload(**data)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def detail(self, image_id, product=None):
        return reverse("admin-product-image", args=[(product or self.product).id, image_id])

    def product_images(self):
        response = self.client.get(reverse("admin-product", args=[self.product.id]))
        return response.data["data"]["images"]

    def make_foreign(self):
        category = Category.objects.create(client=self.other_store, name="O", slug="o")
        product = Product.objects.create(
            client=self.other_store, category=category, name="F", slug="f",
        )
        image = ProductImage.objects.create(
            client=self.other_store, product=product, image="products/f.png",
        )
        return product, image

    def test_upload_stores_the_file_and_returns_its_url(self):
        data = self.make()

        image = ProductImage.objects.get()
        self.assertEqual(image.client, self.store)
        self.assertEqual(image.product, self.product)
        self.assertIsNone(image.variant)
        self.assertEqual(image.status, "ACTIVE")
        self.assertEqual(data["sort_order"], 0)
        self.assertEqual(data["url"], image.image.url)
        self.assertTrue(data["url"].startswith("/media/products/1/"))
        self.assertTrue(data["url"].endswith(".png"))
        self.assertTrue(Path(image.image.path).is_file())
        self.assertEqual(self.product_images()[0]["id"], data["id"])

    def test_stored_name_is_random_and_matches_the_real_format(self):
        jpeg = self.make(file=picture("JPEG", "evil.png"))
        again = self.make(file=picture("JPEG", "evil.png"))

        self.assertTrue(jpeg["url"].endswith(".jpg"))
        self.assertNotIn("evil", jpeg["url"])
        self.assertNotEqual(jpeg["url"], again["url"])

        self.assertTrue(self.make(file=picture("WEBP", "a.webp"))["url"].endswith(".webp"))

    def test_new_images_go_to_the_end_unless_ordered(self):
        first = self.make()
        second = self.make()
        zero = self.make(sort_order=0)

        self.assertEqual((first["sort_order"], second["sort_order"]), (0, 1))
        self.assertEqual(
            [image["id"] for image in self.product_images()],
            [first["id"], zero["id"], second["id"]],
        )

    def test_bad_files_are_rejected(self):
        gif = picture("GIF", "a.gif")
        not_an_image = SimpleUploadedFile("a.png", b"not really a picture")
        too_big = SimpleUploadedFile("a.png", picture().read() + b"0" * (5 * 1024 * 1024))

        for file in (gif, not_an_image, too_big):
            response = self.upload(file=file)
            self.assertEqual(response.status_code, 400, file.name)
            self.assertIn("image", response.data)

        response = self.client.post(
            reverse("admin-product-images", args=[self.product.id]), {}, format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ProductImage.objects.exists())

    def test_a_product_has_at_most_ten_active_images(self):
        for _ in range(10):
            self.make()

        response = self.upload()
        self.assertEqual(response.status_code, 400)
        self.assertIn("image", response.data)
        self.assertEqual(ProductImage.objects.count(), 10)

        # Removing one makes room again.
        self.client.delete(self.detail(self.product_images()[0]["id"]))
        self.assertEqual(self.upload().status_code, 201)

    def test_variant_link_must_be_a_variant_of_this_product(self):
        other = Product.objects.create(
            client=self.store, category=self.product.category, name="Cap", slug="cap",
        )
        foreign_variant = ProductVariant.objects.create(
            client=self.store, product=other, sku="B", price="1.00",
        )

        linked = self.make(variant_id=self.variant.id)
        self.assertEqual(linked["variant_id"], self.variant.id)

        for variant_id in (foreign_variant.id, 9999):
            response = self.upload(variant_id=variant_id)
            self.assertEqual(response.status_code, 400)
            self.assertIn("variant_id", response.data)

        response = self.client.patch(
            self.detail(linked["id"]), {"variant_id": foreign_variant.id}, format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ProductImage.objects.count(), 1)

    def test_update_changes_the_variant_link_and_order(self):
        image = self.make()

        response = self.client.patch(
            self.detail(image["id"]),
            {"variant_id": self.variant.id, "sort_order": 5},
            format="json",
        )
        self.assertEqual(response.data["data"]["variant_id"], self.variant.id)
        self.assertEqual(response.data["data"]["sort_order"], 5)

        response = self.client.patch(self.detail(image["id"]), {"variant_id": None}, format="json")
        self.assertIsNone(response.data["data"]["variant_id"])
        self.assertEqual(response.data["data"]["sort_order"], 5)

    def test_delete_keeps_the_row_and_file_but_hides_the_image(self):
        image = self.make()
        path = Path(ProductImage.objects.get().image.path)

        response = self.client.delete(self.detail(image["id"]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["status"], "INACTIVE")
        self.assertEqual(ProductImage.objects.get().status, "INACTIVE")
        self.assertTrue(path.is_file())
        self.assertEqual(self.product_images(), [])
        self.assertEqual(self.client.delete(self.detail(image["id"])).status_code, 404)
        self.assertEqual(
            self.client.patch(self.detail(image["id"]), {"sort_order": 1}, format="json").status_code,
            404,
        )

    def test_another_stores_data_is_unreachable(self):
        product, image = self.make_foreign()
        mine = self.make()

        self.assertEqual(self.upload(product=product).status_code, 404)
        self.assertEqual(
            self.client.patch(self.detail(image.id, product), {"sort_order": 1}, format="json").status_code,
            404,
        )
        self.assertEqual(self.client.delete(self.detail(image.id, product)).status_code, 404)
        # An image of another product is not reachable through this one.
        self.assertEqual(self.client.delete(self.detail(image.id)).status_code, 404)
        self.assertEqual(self.client.delete(self.detail(mine["id"], product)).status_code, 404)

        image.refresh_from_db()
        self.assertEqual(image.status, "ACTIVE")
        self.assertEqual(ProductImage.objects.get(id=mine["id"]).status, "ACTIVE")

    def test_anonymous_and_customers_are_rejected(self):
        image = self.make()
        user = User.objects.create(
            client=self.store, email="u@example.com", status=User.Status.ACTIVE,
        )

        for login_as_customer in (False, True):
            self.client.credentials()
            if login_as_customer:
                token = JWTService.generate_access_token(user, "user_id")
                self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

            for response in (
                self.upload(),
                self.client.patch(self.detail(image["id"]), {"sort_order": 1}, format="json"),
                self.client.delete(self.detail(image["id"])),
            ):
                self.assertEqual(response.status_code, 401)

        self.assertEqual(ProductImage.objects.count(), 1)
