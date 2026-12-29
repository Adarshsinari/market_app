import shutil
import tempfile

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.test_product_image_api import picture
from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService

from .banner_services import MAX_ACTIVE_BANNERS
from .models import Banner


MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class BannerAPITests(APITestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.store = self.make_store(1)
        self.other = self.make_store(2)
        admin = StoreAdmin.objects.create(
            client=self.store, email="a@example.com", name="A",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )
        token = JWTService.generate_access_token(admin, "store_admin_id")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def make_store(self, number):
        return Client.objects.create(
            id=number, name=f"Store {number}", email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def create(self, **data):
        data = {"title": "Big sale", "image": picture(), **data}
        return self.client.post(reverse("admin-banners"), data, format="multipart")

    def make(self, **data):
        response = self.create(**data)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def shop(self):
        self.client.credentials()
        return self.client.get(reverse("store-banners")).data["data"]

    def test_create_and_the_public_sees_it(self):
        data = self.make(subtitle="Up to 50% off", button_label="Shop now", link="/c/shoes")

        self.assertEqual((data["title"], data["status"], data["sort_order"]), ("Big sale", "ACTIVE", 0))
        self.assertTrue(data["image"].startswith("/media/banners/1/"))
        self.assertTrue(Banner.objects.get().image.storage.exists(Banner.objects.get().image.name))

        public = self.shop()
        self.assertEqual(len(public), 1)
        self.assertEqual(set(public[0]), {"id", "title", "subtitle", "button_label", "link", "image"})

    def test_new_banners_go_to_the_end_and_the_public_list_is_ordered(self):
        first = self.make(title="One")
        second = self.make(title="Two")
        self.make(title="Three", sort_order=0)
        self.client.patch(reverse("admin-banner", args=[first["id"]]), {"sort_order": 9}, format="json")

        self.assertEqual(second["sort_order"], 1)
        self.assertEqual([b["title"] for b in self.shop()], ["Three", "Two", "One"])

    def test_rejects_bad_input(self):
        # Only the picture is required: the title, text, button and link are all optional.
        bare = self.client.post(reverse("admin-banners"), {"image": picture()}, format="multipart")
        self.assertEqual(bare.status_code, 201, bare.data)
        self.assertEqual((bare.data["data"]["title"], bare.data["data"]["link"]), ("", ""))
        self.assertEqual(self.client.post(reverse("admin-banners"), {"title": "x"}, format="multipart").status_code, 400)
        self.assertEqual(self.create(image=picture("GIF", "a.gif")).status_code, 400)
        for link in ("javascript:alert(1)", "//evil.com", "shop"):
            self.assertEqual(self.create(link=link).status_code, 400, link)
        self.assertEqual(self.create(button_label="Go").status_code, 400)  # a button needs a link
        for link in ("/", "/c/shoes", "https://example.com/offer"):
            self.assertEqual(self.create(link=link).status_code, 201, link)

    def test_update_and_replace_picture(self):
        banner = self.make()
        url = reverse("admin-banner", args=[banner["id"]])

        response = self.client.patch(url, {"title": "New", "link": "/p/x"}, format="json")
        self.assertEqual((response.data["data"]["title"], response.data["data"]["link"]), ("New", "/p/x"))

        before = Banner.objects.get().image.name
        self.client.patch(url, {"image": picture(name="b.png")}, format="multipart")
        self.assertNotEqual(Banner.objects.get().image.name, before)

    def test_delete_hides_it_and_it_can_come_back(self):
        banner = self.make()
        url = reverse("admin-banner", args=[banner["id"]])

        self.client.delete(url)

        self.assertEqual(Banner.objects.get().status, "INACTIVE")
        self.assertEqual(self.shop(), [])
        self.client.credentials(HTTP_AUTHORIZATION=self.token())
        self.assertEqual([b["status"] for b in self.client.get(reverse("admin-banners")).data["data"]], ["INACTIVE"])
        self.client.patch(url, {"status": "ACTIVE"}, format="json")
        self.assertEqual(len(self.shop()), 1)

    def token(self):
        admin = StoreAdmin.objects.get()
        return f"Bearer {JWTService.generate_access_token(admin, 'store_admin_id')}"

    def test_limit_on_visible_banners(self):
        for number in range(MAX_ACTIVE_BANNERS):
            self.make(title=f"B{number}")

        self.assertEqual(self.create().status_code, 400)
        hidden = self.create(status="INACTIVE")  # hidden ones do not count
        self.assertEqual(hidden.status_code, 201)
        response = self.client.patch(
            reverse("admin-banner", args=[hidden.data["data"]["id"]]), {"status": "ACTIVE"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_stores_are_separate(self):
        foreign = Banner.objects.create(client=self.other, title="Theirs", image="banners/2/x.png")
        mine = self.make()

        self.assertEqual([b["id"] for b in self.client.get(reverse("admin-banners")).data["data"]], [mine["id"]])
        self.assertEqual(self.client.patch(reverse("admin-banner", args=[foreign.id]), {"title": "x"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(reverse("admin-banner", args=[foreign.id])).status_code, 404)
        self.assertEqual([b["title"] for b in self.shop()], ["Big sale"])

    def test_needs_an_admin(self):
        self.client.credentials()
        self.assertEqual(self.client.get(reverse("admin-banners")).status_code, 401)
