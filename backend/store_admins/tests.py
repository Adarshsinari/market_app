from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from clients.models import Client
from user_authentication.models import OtpVerification, RefreshToken
from users.models import User

from .models import StoreAdmin


class StoreAdminAuthTests(APITestCase):
    email = "owner@example.com"
    otp = "123456"

    def setUp(self):
        cache.clear()  # resets rate limit counters
        # TenantMiddleware currently resolves every request to Client id=1.
        self.store = self.make_store(1)
        self.admin = self.make_admin(self.store)

    def make_store(self, number):
        return Client.objects.create(
            id=number,
            name=f"Store {number}",
            email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com",
            status=Client.Status.ACTIVE,
        )

    def make_admin(self, store, email=email, **fields):
        fields.setdefault("status", StoreAdmin.Status.ACTIVE)
        fields.setdefault("role", StoreAdmin.Role.ADMIN)
        return StoreAdmin.objects.create(
            client=store,
            email=email,
            name="Owner",
            **fields,
        )

    def post(self, name, data):
        return self.client.post(reverse(name), data, format="json")

    def send(self, name="admin-send-otp", email=email):
        with patch(
            "user_authentication.services.generate_otp", return_value=self.otp
        ):
            return self.post(name, {"email": email})

    def verify(self, otp=otp, name="admin-verify-otp", email=email):
        return self.post(name, {"email": email, "otp": otp})

    def login(self):
        self.send()
        return self.verify().data

    def user_login(self):
        """Log in a customer who has the same email as the admin."""
        self.send("send-otp")
        return self.verify(name="verify-otp").data

    def get_with_token(self, name, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        return self.client.get(reverse(name))

    def test_login_and_profile(self):
        self.assertEqual(self.send().status_code, 200)
        self.assertEqual(len(mail.outbox), 1)

        response = self.verify()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["admin"]["role"], "ADMIN")

        profile = self.get_with_token("admin-me", response.data["access_token"])
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["data"]["email"], self.email)

        self.admin.refresh_from_db()
        self.assertIsNotNone(self.admin.last_login_at)

    def test_login_does_not_create_a_customer(self):
        self.login()
        self.assertFalse(User.objects.exists())

    def test_profile_needs_a_token(self):
        self.assertEqual(self.client.get(reverse("admin-me")).status_code, 401)

    def test_unknown_and_inactive_emails_look_the_same_and_get_nothing(self):
        self.make_admin(
            self.store, "off@example.com", status=StoreAdmin.Status.INACTIVE,
            role=StoreAdmin.Role.SUPER_USER,  # a store has only one ADMIN
        )
        known = self.send()
        mail.outbox.clear()
        OtpVerification.objects.all().delete()

        for email in ("nobody@example.com", "off@example.com"):
            response = self.send(email=email)
            self.assertEqual(response.status_code, known.status_code)
            self.assertEqual(response.data, known.data)
            self.assertEqual(self.verify(email=email).data["message"], "Invalid OTP")

        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(OtpVerification.objects.exists())
        self.assertEqual(StoreAdmin.objects.count(), 2)

    def test_second_request_looks_the_same_and_sends_nothing(self):
        first = self.send()
        second = self.send()
        self.assertEqual(second.data, first.data)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(OtpVerification.objects.count(), 1)

    def test_email_failure_looks_the_same_and_saves_nothing(self):
        with patch(
            "user_authentication.emails.send_mail",
            side_effect=Exception("smtp"),
        ), self.assertLogs(level="ERROR"):
            response = self.send()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(OtpVerification.objects.exists())

    def test_attempts_are_limited_without_a_distinct_message(self):
        self.send()
        for _ in range(5):
            self.verify("000000")
        response = self.verify()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["message"], "Invalid OTP")
        self.assertEqual(OtpVerification.objects.get().attempts, 5)

    def test_expired_otp_is_rejected(self):
        self.send()
        OtpVerification.objects.update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.assertEqual(self.verify().status_code, 400)

    def test_admin_of_another_store_cannot_sign_in(self):
        other = self.make_store(2)
        self.make_admin(other, "other@example.com")
        self.send(email="other@example.com")
        self.assertEqual(len(mail.outbox), 0)

    def test_token_stops_working_if_admin_moves_store_or_is_disabled(self):
        token = self.login()["access_token"]

        for change in (
            {"client": self.make_store(2)},
            {"client": self.store, "status": StoreAdmin.Status.INACTIVE},
        ):
            StoreAdmin.objects.update(**change)
            self.assertEqual(
                self.get_with_token("admin-me", token).status_code, 401
            )

    def test_customer_and_admin_access_tokens_are_not_interchangeable(self):
        admin_token = self.login()["access_token"]
        user_token = self.user_login()["access_token"]

        self.assertEqual(
            self.get_with_token("admin-me", user_token).status_code, 401
        )
        self.assertEqual(
            self.get_with_token("user-me", admin_token).status_code, 401
        )

    def test_customer_and_admin_refresh_tokens_are_not_interchangeable(self):
        admin_token = self.login()["refresh_token"]
        user_token = self.user_login()["refresh_token"]

        for name, token in (
            ("admin-refresh-token", user_token),
            ("refresh-token", admin_token),
        ):
            response = self.post(name, {"refresh_token": token})
            self.assertEqual(response.status_code, 401)

        # Logging out on the wrong side must not revoke anything.
        self.post("admin-logout", {"refresh_token": user_token})
        self.post("logout", {"refresh_token": admin_token})
        self.assertFalse(RefreshToken.objects.filter(revoked=True).exists())

    def test_customer_otp_does_not_work_for_admin(self):
        self.send("send-otp")
        self.assertEqual(self.verify().status_code, 400)

    def test_refresh_rotates_and_logout_revokes(self):
        old = self.login()["refresh_token"]
        response = self.post("admin-refresh-token", {"refresh_token": old})
        self.assertEqual(response.status_code, 200)
        new = response.data["refresh_token"]

        reused = self.post("admin-refresh-token", {"refresh_token": old})
        self.assertEqual(reused.status_code, 401)

        self.post("admin-logout", {"refresh_token": new})
        after = self.post("admin-refresh-token", {"refresh_token": new})
        self.assertEqual(after.status_code, 401)

    def test_inactive_admin_cannot_refresh(self):
        token = self.login()["refresh_token"]
        StoreAdmin.objects.update(status=StoreAdmin.Status.INACTIVE)
        response = self.post("admin-refresh-token", {"refresh_token": token})
        self.assertEqual(response.status_code, 401)

    def test_database_requires_exactly_one_account(self):
        user = User.objects.create(
            client=self.store, email=self.email, status=User.Status.ACTIVE
        )
        for accounts in ({}, {"user": user, "store_admin": self.admin}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                RefreshToken.objects.create(
                    client=self.store,
                    token_hash="x",
                    expires_at=timezone.now(),
                    **accounts,
                )


class CreateStoreAdminCommandTests(APITestCase):

    def setUp(self):
        Client.objects.create(
            id=1, name="Acme", email="acme@example.com",
            domain="testserver", status=Client.Status.ACTIVE,
        )

    def create(self, client=1, email="Owner@Example.com"):
        call_command(
            "create_store_admin",
            client=client, email=email, name="Owner", stdout=StringIO(),
        )

    def test_creates_an_active_owner(self):
        self.create()
        admin = StoreAdmin.objects.get()
        self.assertEqual(admin.email, "owner@example.com")
        self.assertEqual(admin.role, StoreAdmin.Role.ADMIN)
        self.assertEqual(admin.status, StoreAdmin.Status.ACTIVE)

    def test_rejects_bad_input(self):
        self.create()
        for arguments in (
            {},  # duplicate email
            {"client": 99, "email": "a@example.com"},
            {"email": "not-an-email"},
        ):
            with self.subTest(arguments), self.assertRaises(CommandError):
                self.create(**arguments)
        self.assertEqual(StoreAdmin.objects.count(), 1)
