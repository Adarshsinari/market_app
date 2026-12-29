from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService

from .models import StorePolicy


class PolicyTests(APITestCase):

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
        self.sign_in()

    def sign_in(self):
        token = JWTService.generate_access_token(self.admin, "store_admin_id")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def put(self, slug, content):
        return self.client.put(reverse("admin-policy", args=[slug]), {"content": content}, format="json")

    def shop(self, slug, host=None):
        self.client.credentials()
        extra = {"HTTP_HOST": host} if host else {}
        response = self.client.get(reverse("store-policy", args=[slug]), **extra)
        self.sign_in()
        return response

    def test_all_four_are_listed_even_before_anything_is_written(self):
        rows = self.client.get(reverse("admin-policies")).data["data"]

        self.assertEqual(
            [(r["slug"], r["title"], r["published"]) for r in rows],
            [
                ("privacy-policy", "Privacy policy", False),
                ("refund-policy", "Refund policy", False),
                ("terms-of-service", "Terms of service", False),
                ("shipping-policy", "Shipping policy", False),
            ],
        )

    def test_write_edit_and_the_shop_shows_it(self):
        response = self.put("refund-policy", "  Returns within 7 days.\n\nRefunds go to the original method.  ")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["content"], "Returns within 7 days.\n\nRefunds go to the original method.")
        self.assertTrue(response.data["data"]["published"])

        self.put("refund-policy", "Returns within 10 days.")
        self.assertEqual(StorePolicy.objects.count(), 1)  # edited, not duplicated

        page = self.shop("refund-policy").data["data"]
        self.assertEqual((page["title"], page["content"], page["published"]), ("Refund policy", "Returns within 10 days.", True))
        self.assertTrue(self.shop("privacy-policy").data["data"]["published"] is False)

    def test_empty_text_unpublishes_the_page(self):
        self.put("terms-of-service", "Be nice.")
        self.put("terms-of-service", "   ")

        page = self.shop("terms-of-service").data["data"]

        self.assertEqual((page["content"], page["published"]), ("", False))

    def test_each_store_has_its_own_text(self):
        self.put("privacy-policy", "Store one's privacy policy.")

        self.client.credentials()
        theirs = self.client.get(reverse("store-policy", args=["privacy-policy"]), HTTP_HOST="s2.example.com")

        self.assertEqual(theirs.status_code, 200)
        self.assertFalse(theirs.data["data"]["published"])

    def test_bad_input(self):
        self.assertEqual(self.put("cookie-policy", "x").status_code, 404)
        self.assertEqual(self.shop("copyright").status_code, 404)  # not an editable page
        self.assertEqual(self.put("privacy-policy", "x" * 50001).status_code, 400)
        self.assertEqual(self.client.put(reverse("admin-policy", args=["privacy-policy"]), {}, format="json").status_code, 400)

    def test_markup_is_kept_as_text(self):
        self.put("shipping-policy", "<script>alert(1)</script> Ships in 3 days.")

        self.assertEqual(self.shop("shipping-policy").data["data"]["content"], "<script>alert(1)</script> Ships in 3 days.")

    def test_admin_only(self):
        self.client.credentials()
        self.assertEqual(self.client.get(reverse("admin-policies")).status_code, 401)
        self.assertEqual(self.put("privacy-policy", "x").status_code, 401)
