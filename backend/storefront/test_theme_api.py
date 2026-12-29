import shutil
import tempfile

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.test_product_image_api import picture
from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService


MEDIA_ROOT = tempfile.mkdtemp()

BLANK = {
    "banner_width": "WIDE", "sections_width": "WIDE",
    "gradient_bg_enabled": False, "sections_bg_enabled": False,
    "background_color": "", "gradient_bg_color": "", "gradient_bg_color3": "", "gradient_bg_direction": "DOWN", "surface_color": "",
    "text_color": "", "button_color": "", "categories_color": "",
    "latest_color": "", "bestsellers_color": "", "custom_color": "",
}
NO_PICTURES = {"logo": None, "favicon": None}


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ThemeTests(APITestCase):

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
        self.assertEqual(self.shop_theme(), BLANK | NO_PICTURES)
        self.assertEqual(self.client.get(reverse("admin-theme")).data["data"], BLANK | NO_PICTURES)

    def test_saved_colours_show_on_the_public_store_page(self):
        response = self.put(background_color="#FFF7ED", text_color="#1c1917", button_color="#c2410c")
        self.assertEqual(response.status_code, 200, response.data)

        self.client.credentials()
        self.assertEqual(
            self.shop_theme(),
            BLANK | {"background_color": "#fff7ed", "text_color": "#1c1917", "button_color": "#c2410c"} | NO_PICTURES,
        )

    def test_gradient_and_section_colours(self):
        response = self.put(
            gradient_bg_enabled=True, sections_bg_enabled=True,
            background_color="#FFE4E6", gradient_bg_color="#E0F2FE", gradient_bg_direction="DIAGONAL",
            categories_color="#111827", latest_color="#ffffff",
        )
        self.assertEqual(response.status_code, 200, response.data)

        self.assertEqual(
            self.shop_theme(),
            BLANK | NO_PICTURES | {
                "gradient_bg_enabled": True, "sections_bg_enabled": True,
                "background_color": "#ffe4e6", "gradient_bg_color": "#e0f2fe", "gradient_bg_direction": "DIAGONAL",
                "categories_color": "#111827", "latest_color": "#ffffff",
            },
        )

    def test_switches_off_hide_the_colours_from_the_store_but_keep_them(self):
        self.put(
            gradient_bg_enabled=True, sections_bg_enabled=True, background_color="#ffe4e6", gradient_bg_color="#e0f2fe",
            categories_color="#111827", latest_color="#ffffff", bestsellers_color="#222222", custom_color="#333333",
        )
        self.put(
            gradient_bg_enabled=False, sections_bg_enabled=False, background_color="#ffe4e6", gradient_bg_color="#e0f2fe",
            categories_color="#111827", latest_color="#ffffff", bestsellers_color="#222222", custom_color="#333333",
        )

        shop = self.shop_theme()
        self.assertEqual(
            (shop["background_color"], shop["gradient_bg_color"], shop["categories_color"], shop["latest_color"], shop["bestsellers_color"], shop["custom_color"]),
            ("#ffe4e6", "", "", "", "", ""),
        )

        mine = self.client.get(reverse("admin-theme")).data["data"]
        self.assertEqual((mine["gradient_bg_color"], mine["categories_color"], mine["gradient_bg_enabled"]), ("#e0f2fe", "#111827", False))

        self.put(
            gradient_bg_enabled=True, background_color="#ffe4e6", gradient_bg_color="#e0f2fe",
            categories_color="#111827", latest_color="#ffffff", bestsellers_color="#222222", custom_color="#333333",
        )
        shop = self.shop_theme()
        self.assertEqual((shop["gradient_bg_color"], shop["categories_color"]), ("#e0f2fe", ""))

    def test_widths_are_one_of_the_offered_choices(self):
        self.assertEqual(self.put(banner_width="FULL", sections_width="NARROW").status_code, 200)

        shop = self.shop_theme()
        self.assertEqual((shop["banner_width"], shop["sections_width"]), ("FULL", "NARROW"))

        self.assertEqual(self.put(banner_width="HUGE").status_code, 400)
        self.assertEqual(self.put(sections_width="").status_code, 400)

    def test_a_gradient_needs_its_first_colour(self):
        response = self.put(gradient_bg_color="#E0F2FE")
        self.assertEqual(response.status_code, 400)
        self.assertIn("gradient_bg_color", response.data["errors"] if "errors" in response.data else response.data)

        self.assertEqual(self.put(background_color="#ffffff", gradient_bg_direction="UP").status_code, 400)

    def test_bad_section_colours_are_rejected(self):
        for field in ("categories_color", "latest_color", "bestsellers_color", "custom_color", "gradient_bg_color"):
            self.assertEqual(self.put(background_color="#ffffff", **{field: "blue"}).status_code, 400, field)

    def test_clearing_goes_back_to_the_default(self):
        self.put(background_color="#ffffff")
        self.put()
        self.assertEqual(self.shop_theme(), BLANK | NO_PICTURES)

    def test_bad_colours_are_rejected(self):
        for bad in ("red", "#fff", "#12345g", "ffffff", "#1234567"):
            self.assertEqual(self.put(text_color=bad).status_code, 400, bad)

    def test_themes_are_per_store(self):
        self.put(button_color="#123456")
        self.assertEqual(self.shop_theme(host="s2.example.com"), BLANK | NO_PICTURES)

    def test_only_the_store_admin_can_change_it(self):
        self.client.credentials()
        self.assertEqual(self.client.put(reverse("admin-theme"), BLANK, format="json").status_code, 401)
        self.assertEqual(self.client.get(reverse("admin-theme")).status_code, 401)

    def upload(self, kind, file=None):
        return self.client.post(reverse(f"admin-theme-{kind}"), {"image": file or picture()}, format="multipart")

    def test_logo_and_favicon_upload_show_on_the_store_and_can_be_removed(self):
        for kind in ("logo", "favicon"):
            response = self.upload(kind)
            self.assertEqual(response.status_code, 200, response.data)
            self.assertTrue(response.data["data"][kind].startswith(f"/media/brand/{self.store.id}/"))

        info = self.shop_theme()
        self.assertTrue(info["logo"] and info["favicon"] and info["logo"] != info["favicon"])

        self.assertEqual(self.client.delete(reverse("admin-theme-logo")).status_code, 200)
        info = self.shop_theme()
        self.assertEqual((info["logo"], bool(info["favicon"])), (None, True))

    def test_saving_colours_keeps_the_pictures(self):
        self.upload("logo")
        self.put(text_color="#111111")
        self.assertTrue(self.shop_theme()["logo"])

    def test_bad_pictures_are_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        fake = SimpleUploadedFile("logo.png", b"not an image", content_type="image/png")
        response = self.upload("logo", fake)

        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.shop_theme()["logo"])

    def test_pictures_are_per_store_and_admin_only(self):
        self.upload("logo")
        self.assertIsNone(self.shop_theme(host="s2.example.com")["logo"])

        self.client.credentials()
        self.assertEqual(self.client.post(reverse("admin-theme-logo"), {}, format="multipart").status_code, 401)
        self.assertEqual(self.client.delete(reverse("admin-theme-favicon")).status_code, 401)

    def test_row_colours_survive_saving_a_row_and_back(self):
        from .models import StorefrontSettings

        self.put(latest_color="#111111", custom_color="#222222", surface_color="#333333")
        self.client.put(
            reverse("admin-latest"), {"enabled": True, "placement": "TOP", "title": "Fresh", "count": 8}, format="json"
        )

        row = StorefrontSettings.objects.get(client=self.store)
        self.assertEqual(row.latest, {"enabled": True, "placement": "TOP", "title": "Fresh", "color": "#111111", "count": 8})
        self.assertEqual((row.custom["color"], row.general["surface_color"]), ("#222222", "#333333"))

    def test_a_gradient_can_have_a_third_colour_but_only_after_the_second(self):
        self.put(background_color="#111111", gradient_bg_enabled=True, gradient_bg_color="#222222", gradient_bg_color3="#333333")
        self.assertEqual(self.shop_theme()["gradient_bg_color3"], "#333333")

        response = self.put(background_color="#111111", gradient_bg_color3="#333333")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.put(background_color="#111111", gradient_bg_color="#222222", gradient_bg_color3="blue").status_code, 400)

        # Switching the gradient off hides both extra colours from the store but keeps them.
        self.put(background_color="#111111", gradient_bg_enabled=False, gradient_bg_color="#222222", gradient_bg_color3="#333333")
        shop = self.shop_theme()
        self.assertEqual((shop["gradient_bg_color"], shop["gradient_bg_color3"]), ("", ""))
        self.assertEqual(self.client.get(reverse("admin-theme")).data["data"]["gradient_bg_color3"], "#333333")
