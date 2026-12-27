import shutil
import tempfile

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService

from .models import Category
from .test_product_image_api import picture

MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class CategoryImageTests(APITestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.store = Client.objects.create(
            id=1, name="S1", email="s1@example.com", domain="testserver", status="ACTIVE"
        )
        other = Client.objects.create(
            id=2, name="S2", email="s2@example.com", domain="s2.example.com", status="ACTIVE"
        )
        admin = StoreAdmin.objects.create(
            client=self.store, email="a@example.com", name="A",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )
        token = JWTService.generate_access_token(admin, "store_admin_id")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.category = Category.objects.create(client=self.store, name="Shoes", slug="shoes")
        self.foreign = Category.objects.create(client=other, name="Other", slug="other")

    def url(self, category=None):
        return reverse("admin-category-image", args=[(category or self.category).id])

    def upload(self, file=None, category=None):
        return self.client.post(self.url(category), {"image": file or picture()}, format="multipart")

    def test_upload_shows_in_admin_and_storefront(self):
        response = self.upload()

        self.assertEqual(response.status_code, 200, response.data)
        url = response.data["data"]["image"]
        self.assertTrue(url.startswith("/media/categories/1/"))
        self.assertEqual(self.client.get(reverse("admin-categories")).data["data"][0]["image"], url)
        self.assertEqual(self.client.get(reverse("store-categories")).data["data"][0]["image"], url)

    def test_no_picture_is_null(self):
        self.assertIsNone(self.client.get(reverse("store-categories")).data["data"][0]["image"])
        self.assertIsNone(self.client.get(reverse("admin-categories")).data["data"][0]["image"])

    def test_remove_clears_it_but_keeps_the_file(self):
        self.upload()
        name = Category.objects.get(id=self.category.id).image.name

        response = self.client.delete(self.url())

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["data"]["image"])
        category = Category.objects.get(id=self.category.id)
        self.assertFalse(category.image)
        self.assertTrue(category.image.storage.exists(name))

    def test_bad_files_are_rejected(self):
        self.assertEqual(self.upload(picture("GIF", "a.gif")).status_code, 400)
        self.assertEqual(self.client.post(self.url(), {}, format="multipart").status_code, 400)

    def test_another_stores_category_is_404_and_login_is_needed(self):
        self.assertEqual(self.upload(category=self.foreign).status_code, 404)
        self.assertEqual(self.client.delete(self.url(self.foreign)).status_code, 404)
        self.client.credentials()
        self.assertEqual(self.upload().status_code, 401)
