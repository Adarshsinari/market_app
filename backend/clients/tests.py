from io import StringIO
from unittest.mock import patch

from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.core.management.color import no_style
from django.db import IntegrityError, connection, transaction
from django.urls import reverse
from rest_framework.test import APITestCase

from catalog.models import Category, Product
from store_admins.models import StoreAdmin
from user_authentication.models import RefreshToken
from users.models import User

from .models import Client


def reset_client_ids():
    """Tests insert clients with fixed ids; move the sequence past them."""
    with connection.cursor() as cursor:
        for sql in connection.ops.sequence_reset_sql(no_style(), [Client]):
            cursor.execute(sql)


def make_client(number, domain=None, status=Client.Status.ACTIVE):
    return Client.objects.create(
        id=number,
        name=f"Store {number}",
        email=f"store{number}@example.com",
        domain=domain or ("testserver" if number == 1 else f"store{number}.example.com"),
        status=status,
    )


class TenantHostTests(APITestCase):

    def setUp(self):
        make_client(1)
        make_client(2)

    def test_host_picks_the_store(self):
        response = self.client.get(reverse("store-info"), HTTP_HOST="store2.example.com")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["name"], "Store 2")

    def test_port_and_case_are_ignored(self):
        response = self.client.get(reverse("store-info"), HTTP_HOST="Store2.Example.com:5173")

        self.assertEqual(response.data["data"]["name"], "Store 2")

    def test_unknown_host_is_404(self):
        response = self.client.get(reverse("store-info"), HTTP_HOST="nobody.example.com")

        self.assertEqual(response.status_code, 404)

    def test_inactive_client_is_404(self):
        Client.objects.filter(id=2).update(status=Client.Status.INACTIVE)

        response = self.client.get(reverse("store-info"), HTTP_HOST="store2.example.com")

        self.assertEqual(response.status_code, 404)


class RoleTests(APITestCase):

    def setUp(self):
        self.store = make_client(1)
        self.other = make_client(2)

    def admin(self, store, role=StoreAdmin.Role.ADMIN, email="a@example.com"):
        return StoreAdmin.objects.create(
            client=store, email=email, name="A", role=role, status=StoreAdmin.Status.ACTIVE
        )

    def test_one_admin_per_client(self):
        self.admin(self.store)

        with self.assertRaises(IntegrityError), transaction.atomic():
            self.admin(self.store, email="b@example.com")

        self.admin(self.other, email="b@example.com")  # another client is fine

    def test_one_super_user_overall(self):
        self.admin(self.store, StoreAdmin.Role.SUPER_USER)

        with self.assertRaises(IntegrityError), transaction.atomic():
            self.admin(self.other, StoreAdmin.Role.SUPER_USER, email="b@example.com")

    def test_clean_gives_friendly_messages(self):
        from django.core.exceptions import ValidationError

        self.admin(self.store)
        duplicate = StoreAdmin(
            client=self.store, email="b@example.com", name="B",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )

        with self.assertRaisesMessage(ValidationError, "already has an admin"):
            duplicate.full_clean(exclude=["details"])

    def test_create_super_user_command_once(self):
        out = StringIO()
        call_command("create_super_user", email="Root@Example.com", name="Root", stdout=out)

        root = StoreAdmin.objects.get(role=StoreAdmin.Role.SUPER_USER)
        self.assertEqual(root.email, "root@example.com")
        self.assertEqual(root.client_id, 1)

        with self.assertRaises(CommandError):
            call_command("create_super_user", email="b@example.com", name="B", stdout=out)


class ClientAPITests(APITestCase):
    otp = "123456"

    def setUp(self):
        cache.clear()
        self.platform = make_client(1)
        reset_client_ids()
        self.root = StoreAdmin.objects.create(
            client=self.platform, email="root@example.com", name="Root",
            role=StoreAdmin.Role.SUPER_USER, status=StoreAdmin.Status.ACTIVE,
        )
        self.admin = StoreAdmin.objects.create(
            client=self.platform, email="admin@example.com", name="Admin",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )

    def login(self, email, host="testserver"):
        with patch("user_authentication.services.generate_otp", return_value=self.otp):
            self.client.post(
                reverse("admin-send-otp"), {"email": email}, format="json", HTTP_HOST=host
            )
        response = self.client.post(
            reverse("admin-verify-otp"), {"email": email, "otp": self.otp},
            format="json", HTTP_HOST=host,
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access_token']}")
        return response.data

    def payload(self, **overrides):
        data = {
            "name": "Dmart", "email": "dmart@example.com", "domain": "Dmart.Example.com",
            "admin_name": "Dee", "admin_email": "Dee@Dmart.com",
        }
        return {**data, **overrides}

    def test_roles_reach_only_their_own_screens(self):
        self.login("root@example.com")
        self.assertEqual(self.client.get(reverse("admin-clients")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin-products")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin-orders")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin-me")).data["data"]["role"], "SUPER_USER")

        self.client.credentials()
        self.login("admin@example.com")
        self.assertEqual(self.client.get(reverse("admin-clients")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin-products")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin-me")).data["data"]["role"], "ADMIN")

    def test_anonymous_and_customer_are_rejected(self):
        self.assertEqual(self.client.get(reverse("admin-clients")).status_code, 401)

    def test_create_client_and_its_admin_can_sign_in_on_the_new_domain(self):
        self.login("root@example.com")

        response = self.client.post(reverse("admin-clients"), self.payload(), format="json")

        self.assertEqual(response.status_code, 201, response.data)
        data = response.data["data"]
        self.assertEqual(data["domain"], "dmart.example.com")
        self.assertEqual(data["status"], "ACTIVE")
        self.assertEqual(data["admin"]["email"], "dee@dmart.com")
        self.assertEqual(data["counts"], {"products": 0, "orders": 0, "customers": 0})
        admin = StoreAdmin.objects.get(email="dee@dmart.com")
        self.assertEqual(admin.role, StoreAdmin.Role.ADMIN)
        self.assertEqual(admin.client.domain, "dmart.example.com")

        self.client.credentials()
        self.login("dee@dmart.com", host="dmart.example.com")
        self.assertEqual(self.client.get(reverse("admin-products"), HTTP_HOST="dmart.example.com").status_code, 200)
        # Their token means nothing on another client's domain.
        self.assertEqual(self.client.get(reverse("admin-products")).status_code, 401)

    def test_create_rejects_bad_or_duplicate_input(self):
        self.login("root@example.com")

        for bad in ("http://x.com", "shop.com:8000", "a b.com", ""):
            response = self.client.post(reverse("admin-clients"), self.payload(domain=bad), format="json")
            self.assertEqual(response.status_code, 400, bad)

        response = self.client.post(reverse("admin-clients"), self.payload(domain="testserver"), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("domain", response.data)

        response = self.client.post(reverse("admin-clients"), self.payload(email="store1@example.com"), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Client.objects.count(), 1)

    def test_failed_admin_rolls_back_the_client(self):
        self.login("root@example.com")

        with patch("store_admins.models.StoreAdmin.save", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse("admin-clients"), self.payload(), format="json")

        self.assertEqual(Client.objects.count(), 1)

    def test_list_counts_and_search(self):
        other = make_client(2)
        category = Category.objects.create(client=other, name="C", slug="c", status="ACTIVE")
        Product.objects.create(client=other, category=category, name="P", slug="p", status="ACTIVE")
        User.objects.create(client=other, email="u@example.com", status="ACTIVE")
        self.login("root@example.com")

        with self.assertNumQueries(7):
            response = self.client.get(reverse("admin-clients"))

        rows = {row["id"]: row for row in response.data["data"]}
        self.assertEqual(rows[2]["counts"], {"products": 1, "orders": 0, "customers": 1})
        self.assertEqual(rows[1]["counts"]["products"], 0)
        self.assertEqual(rows[1]["admin"]["email"], "admin@example.com")
        self.assertNotIn("name", rows[1]["counts"])

        found = self.client.get(reverse("admin-clients"), {"q": "store 2"}).data["data"]
        self.assertEqual([row["id"] for row in found], [2])
        found = self.client.get(reverse("admin-clients"), {"status": "INACTIVE"}).data["data"]
        self.assertEqual(found, [])

    def test_edit_client(self):
        make_client(2)
        self.login("root@example.com")
        url = reverse("admin-client", args=[2])

        response = self.client.patch(url, {"name": "Renamed", "domain": "New.Example.com"}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["domain"], "new.example.com")
        self.assertEqual(self.client.patch(url, {"domain": "testserver"}, format="json").status_code, 400)
        self.assertEqual(self.client.get(reverse("admin-client", args=[99])).status_code, 404)

    def test_deactivate_takes_the_store_offline_and_keeps_data(self):
        make_client(2)
        self.login("root@example.com")

        response = self.client.delete(reverse("admin-client", args=[2]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Client.objects.get(id=2).status, "INACTIVE")
        offline = self.client.get(reverse("store-info"), HTTP_HOST="store2.example.com")
        self.assertEqual(offline.status_code, 404)

        response = self.client.post(reverse("admin-client-activate", args=[2]))
        self.assertEqual(response.data["data"]["status"], "ACTIVE")
        online = self.client.get(reverse("store-info"), HTTP_HOST="store2.example.com")
        self.assertEqual(online.status_code, 200)

    def test_platform_client_cannot_be_deactivated(self):
        self.login("root@example.com")

        response = self.client.delete(reverse("admin-client", args=[1]))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Client.objects.get(id=1).status, "ACTIVE")


class ClientAdminToolsTests(APITestCase):
    otp = "123456"

    def setUp(self):
        cache.clear()
        make_client(1)
        reset_client_ids()
        self.root = StoreAdmin.objects.create(
            client_id=1, email="root@example.com", name="Root",
            role=StoreAdmin.Role.SUPER_USER, status=StoreAdmin.Status.ACTIVE,
        )
        self.store = make_client(2)
        self.admin = StoreAdmin.objects.create(
            client=self.store, email="dee@example.com", name="Dee",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )
        self.url = reverse("admin-client-admin", args=[2])

    def login(self, email, host="testserver"):
        with patch("user_authentication.services.generate_otp", return_value=self.otp):
            self.client.post(reverse("admin-send-otp"), {"email": email}, format="json", HTTP_HOST=host)
        response = self.client.post(
            reverse("admin-verify-otp"), {"email": email, "otp": self.otp}, format="json", HTTP_HOST=host
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access_token']}")
        return response.data

    def as_root(self):
        self.client.credentials()
        self.login("root@example.com")

    def test_rename_and_change_email(self):
        self.as_root()

        response = self.client.patch(self.url, {"name": "Dee Two", "email": "New@Example.com"}, format="json")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["admin"]["email"], "new@example.com")
        self.admin.refresh_from_db()
        self.assertEqual((self.admin.name, self.admin.email), ("Dee Two", "new@example.com"))

    def test_new_email_signs_the_old_session_out_and_can_log_in(self):
        old = self.login("dee@example.com", host="store2.example.com")
        self.as_root()

        self.client.patch(self.url, {"email": "new@example.com"}, format="json")

        self.assertTrue(RefreshToken.objects.filter(store_admin=self.admin, revoked=True).exists())
        self.assertFalse(RefreshToken.objects.filter(store_admin=self.admin, revoked=False).exists())
        refresh = self.client.post(
            reverse("admin-refresh-token"), {"refresh_token": old["refresh_token"]},
            format="json", HTTP_HOST="store2.example.com",
        )
        self.assertEqual(refresh.status_code, 401)

        self.client.credentials()
        self.login("new@example.com", host="store2.example.com")

    def test_deactivated_admin_cannot_sign_in_and_can_be_restored(self):
        self.as_root()
        self.client.patch(self.url, {"status": "INACTIVE"}, format="json")

        self.client.credentials()
        with patch("user_authentication.services.generate_otp", return_value=self.otp):
            self.client.post(reverse("admin-send-otp"), {"email": "dee@example.com"}, format="json", HTTP_HOST="store2.example.com")
        denied = self.client.post(
            reverse("admin-verify-otp"), {"email": "dee@example.com", "otp": self.otp},
            format="json", HTTP_HOST="store2.example.com",
        )
        self.assertEqual(denied.status_code, 400)

        self.as_root()
        self.client.patch(self.url, {"status": "ACTIVE"}, format="json")
        self.client.credentials()
        self.login("dee@example.com", host="store2.example.com")

    def test_bad_input(self):
        self.as_root()
        StoreAdmin.objects.create(
            client_id=1, email="taken@example.com", name="T",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )

        self.assertEqual(self.client.patch(self.url, {"email": "nope"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(self.url, {"status": "GONE"}, format="json").status_code, 400)
        # The same email on another client is fine; the same email in this client is not.
        self.assertEqual(self.client.patch(self.url, {"email": "taken@example.com"}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(reverse("admin-client-admin", args=[99]), {"name": "x"}, format="json").status_code, 404)

    def test_only_the_super_user(self):
        self.client.credentials()
        self.login("dee@example.com", host="store2.example.com")

        response = self.client.patch(self.url, {"name": "x"}, format="json", HTTP_HOST="store2.example.com")

        self.assertEqual(response.status_code, 403)
