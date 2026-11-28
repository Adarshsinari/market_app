from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from user_authentication.tokens import JWTService
from users.models import User


class UserProfileViewTests(APITestCase):

    def setUp(self):
        # TenantMiddleware currently resolves every request to Client id=1.
        self.client_obj = Client.objects.create(
            id=1, name="Acme", email="acme@example.com",
            domain="acme.example.com", status="active",
        )
        self.user = User.objects.create(
            client=self.client_obj, email="a@example.com", status="active",
        )
        self.url = reverse("user-me")

    def authenticate(self):
        token = JWTService.generate_access_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_anonymous_requests_are_rejected(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.patch(self.url, {"name": "x"}).status_code, 401)

    def test_inactive_user_is_rejected(self):
        self.authenticate()
        User.objects.filter(id=self.user.id).update(status="inactive")
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_patch_returns_and_stores_new_values(self):
        self.authenticate()
        response = self.client.patch(
            self.url, {"name": "New", "phone_number": "12345"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["data"], {"name": "New", "phone_number": "12345"},
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "New")
        self.assertIsNotNone(self.user.updated_at)

    def test_duplicate_phone_number_is_rejected(self):
        User.objects.create(
            client=self.client_obj, email="b@example.com",
            phone_number="12345", status="active",
        )
        self.authenticate()
        response = self.client.patch(
            self.url, {"phone_number": "12345"}, format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_blank_phone_number_is_stored_as_null(self):
        self.authenticate()
        response = self.client.patch(
            self.url, {"phone_number": ""}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertIsNone(self.user.phone_number)
