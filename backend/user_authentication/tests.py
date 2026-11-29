from datetime import timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from clients.models import Client
from user_authentication.models import OtpVerification, RefreshToken
from users.models import User


class AuthFlowTests(APITestCase):
    email = "a@example.com"

    def setUp(self):
        cache.clear()  # resets rate limit counters
        # TenantMiddleware currently resolves every request to Client id=1.
        Client.objects.create(
            id=1, name="Acme", email="acme@example.com",
            domain="acme.example.com", status="ACTIVE",
        )

    def post(self, name, data):
        return self.client.post(reverse(name), data, format="json")

    def send(self, otp="123456"):
        with patch("user_authentication.services.generate_otp", return_value=otp):
            return self.post("send-otp", {"email": self.email})

    def verify(self, otp="123456"):
        return self.post("verify-otp", {"email": self.email, "otp": otp})

    def login(self):
        self.send()
        return self.verify().data

    def test_login_succeeds(self):
        self.assertEqual(self.send().status_code, 200)
        response = self.verify()
        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.data)
        self.assertIn("refresh_token", response.data)

    def test_resend_blocked_while_otp_pending(self):
        self.send()
        self.assertEqual(self.send().status_code, 400)
        self.assertEqual(OtpVerification.objects.count(), 1)

    def test_resend_allowed_after_use_or_expiry(self):
        self.login()
        self.assertEqual(self.send().status_code, 200)
        OtpVerification.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.send().status_code, 200)

    def test_inactive_user_cannot_request_otp(self):
        User.objects.create(client_id=1, email=self.email, status="INACTIVE")
        self.assertEqual(self.send().status_code, 400)

    def test_email_failure_hides_details_and_saves_nothing(self):
        with patch(
            "user_authentication.emails.send_mail",
            side_effect=Exception("smtp secret"),
        ), self.assertLogs("user_authentication", level="ERROR"):
            response = self.post("send-otp", {"email": self.email})
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("smtp", response.data["message"])
        self.assertEqual(OtpVerification.objects.count(), 0)

    def test_unknown_email_is_rejected(self):
        self.assertEqual(self.verify().status_code, 400)

    def test_user_without_otp_is_rejected(self):
        User.objects.create(client_id=1, email=self.email, status="ACTIVE")
        self.assertEqual(self.verify().status_code, 400)

    def test_used_otp_is_rejected(self):
        self.login()
        self.assertEqual(self.verify().status_code, 400)

    def test_expired_otp_is_rejected(self):
        self.send()
        OtpVerification.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.verify().status_code, 400)

    def test_attempts_are_counted_and_limited(self):
        self.send()
        for _ in range(5):
            self.assertEqual(self.verify("000000").status_code, 400)
        self.assertEqual(OtpVerification.objects.get().attempts, 5)
        self.assertEqual(self.verify().status_code, 400)
        self.assertEqual(self.send().status_code, 400)

    def test_refresh_rotates_token_despite_bad_bearer_header(self):
        old = self.login()["refresh_token"]
        self.client.credentials(HTTP_AUTHORIZATION="Bearer expired")
        response = self.post("refresh-token", {"refresh_token": old})
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["refresh_token"], old)
        reused = self.post("refresh-token", {"refresh_token": old})
        self.assertEqual(reused.status_code, 401)

    def test_expired_refresh_token_is_rejected(self):
        token = self.login()["refresh_token"]
        RefreshToken.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.post("refresh-token", {"refresh_token": token})
        self.assertEqual(response.status_code, 401)

    def test_logout_revokes_refresh_token(self):
        token = self.login()["refresh_token"]
        self.assertEqual(self.post("logout", {"refresh_token": token}).status_code, 200)
        response = self.post("refresh-token", {"refresh_token": token})
        self.assertEqual(response.status_code, 401)

    def test_login_records_last_login(self):
        self.login()
        self.assertIsNotNone(User.objects.get().last_login_at)

    def test_inactive_user_cannot_refresh(self):
        token = self.login()["refresh_token"]
        User.objects.update(status="INACTIVE")
        response = self.post("refresh-token", {"refresh_token": token})
        self.assertEqual(response.status_code, 401)

    def test_inactive_tenant_is_rejected(self):
        Client.objects.update(status="INACTIVE")
        self.assertEqual(self.send().status_code, 404)

    def test_send_otp_is_rate_limited(self):
        for _ in range(5):
            self.send()
        self.assertEqual(self.send().status_code, 429)

    def test_verify_otp_is_rate_limited(self):
        for _ in range(10):
            self.verify()
        self.assertEqual(self.verify().status_code, 429)
