from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService

BLANK = {"background_color": "", "surface_color": "", "text_color": "", "accent_color": "", "font": ""}


class ThemeTests(APITestCase):

    def setUp(self):
        self.store = Client.objects.create(
            id=1, name="S1", email="s1@example.com", domain="testserver", status="ACTIVE"
        )
        self.other = Client.objects.create(
            id=2, name="S2", email="s2@example.com", domain="s2.example.com", status="ACTIVE"
        )
        self.admin = StoreAdmin.objects.create(
            client=self.store, email="a@example.com", name="A",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )
        token = JWTService.generate_access_token(self.admin, "store_admin_id")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def put(self, **values):
        return self.client.put(reverse("admin-theme"), {**BLANK, **values}, format="json")

    def shop_theme(self, host=None):
        extra = {"HTTP_HOST": host} if host else {}
        return self.client.get(reverse("store-info"), **extra).data["data"]["theme"]

    def test_default_theme_is_all_blank_and_reading_it_writes_nothing(self):
        self.assertEqual(self.shop_theme(), BLANK)
        self.assertEqual(self.client.get(reverse("admin-theme")).data["data"], BLANK)

    def test_saved_colours_show_on_the_public_store_page(self):
        response = self.put(background_color="#FFF7ED", text_color="#1c1917", accent_color="#c2410c")
        self.assertEqual(response.status_code, 200, response.data)

        self.client.credentials()
        self.assertEqual(
            self.shop_theme(),
            {"background_color": "#fff7ed", "surface_color": "", "text_color": "#1c1917", "accent_color": "#c2410c", "font": ""},
        )

    def test_font_is_one_of_the_offered_choices(self):
        self.assertEqual(self.put(font="SERIF").status_code, 200)
        self.assertEqual(self.shop_theme()["font"], "SERIF")
        self.assertEqual(self.put(font="Comic Sans").status_code, 400)
        self.assertEqual(self.put().status_code, 200)
        self.assertEqual(self.shop_theme()["font"], "")

    def test_clearing_goes_back_to_the_default(self):
        self.put(background_color="#ffffff")
        self.put()
        self.assertEqual(self.shop_theme(), BLANK)

    def test_bad_colours_are_rejected(self):
        for bad in ("red", "#fff", "#12345g", "ffffff", "#1234567"):
            self.assertEqual(self.put(text_color=bad).status_code, 400, bad)

    def test_themes_are_per_store(self):
        self.put(accent_color="#123456")
        self.assertEqual(self.shop_theme(host="s2.example.com"), BLANK)

    def test_only_the_store_admin_can_change_it(self):
        self.client.credentials()
        self.assertEqual(self.client.put(reverse("admin-theme"), BLANK, format="json").status_code, 401)
        self.assertEqual(self.client.get(reverse("admin-theme")).status_code, 401)
