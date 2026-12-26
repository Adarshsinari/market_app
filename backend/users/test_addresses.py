from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework.test import APITestCase

from clients.models import Client
from store_admins.models import StoreAdmin
from user_authentication.tokens import JWTService

from .address_services import MAX_ADDRESSES
from .models import Address, User

HOME = {
    "name": "Asha Rao",
    "phone": "9876543210",
    "line1": "12 MG Road",
    "city": "Pune",
    "state": "Maharashtra",
    "pincode": "411001",
}


class AddressAPITests(APITestCase):

    def setUp(self):
        # TenantMiddleware currently resolves every request to Client id=1.
        self.store = self.make_store(1)
        self.other_store = self.make_store(2)
        self.user = User.objects.create(client=self.store, email="asha@example.com", status="ACTIVE")
        self.other_user = User.objects.create(client=self.store, email="ben@example.com", status="ACTIVE")
        self.sign_in(self.user)

    def make_store(self, number):
        return Client.objects.create(
            id=number, name=f"Store {number}", email=f"store{number}@example.com",
            domain="testserver" if number == 1 else f"store{number}.example.com", status=Client.Status.ACTIVE,
        )

    def sign_in(self, account, claim="user_id"):
        token = JWTService.generate_access_token(account, claim)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def add(self, **data):
        return self.client.post(reverse("user-addresses"), {**HOME, **data}, format="json")

    def make(self, **data):
        response = self.add(**data)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["data"]

    def detail(self, address_id):
        return reverse("user-address", args=[address_id])

    def defaults(self):
        return list(Address.objects.filter(user=self.user, is_default=True).values_list("id", flat=True))

    def test_the_first_address_becomes_the_default(self):
        first = self.make()
        second = self.make(name="Office")

        self.assertTrue(first["is_default"])
        self.assertFalse(second["is_default"])
        self.assertEqual(Address.objects.get(id=first["id"]).client, self.store)

    def test_a_new_default_replaces_the_old_one(self):
        first = self.make()
        second = self.make(name="Office", is_default=True)

        self.assertEqual(self.defaults(), [second["id"]])

        response = self.client.patch(self.detail(first["id"]), {"is_default": True}, format="json")

        self.assertTrue(response.data["data"]["is_default"])
        self.assertEqual(self.defaults(), [first["id"]])

    def test_the_default_cannot_be_unset_directly(self):
        first = self.make()

        response = self.client.patch(self.detail(first["id"]), {"is_default": False}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.defaults(), [first["id"]])

    def test_the_default_is_listed_first(self):
        self.make(name="One")
        self.make(name="Two")
        third = self.make(name="Three", is_default=True)

        listing = self.client.get(reverse("user-addresses")).data["data"]

        self.assertEqual(listing[0]["id"], third["id"])
        self.assertEqual(len(listing), 3)
        self.assertEqual(
            set(listing[0]),
            {"id", "name", "phone", "line1", "line2", "city", "state", "pincode", "is_default"},
        )

    def test_update_changes_only_the_given_fields(self):
        address = self.make(line2="Flat 4")

        response = self.client.patch(self.detail(address["id"]), {"city": "Mumbai"}, format="json")

        data = response.data["data"]
        self.assertEqual((data["city"], data["line1"], data["line2"]), ("Mumbai", "12 MG Road", "Flat 4"))
        self.assertTrue(data["is_default"])

    def test_deleting_the_default_promotes_another(self):
        first = self.make()
        second = self.make(name="Office")

        response = self.client.delete(self.detail(first["id"]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.defaults(), [second["id"]])
        self.assertEqual(self.client.get(self.detail(first["id"])).status_code, 404)

        self.client.delete(self.detail(second["id"]))
        self.assertFalse(Address.objects.exists())

        # The next one saved is the default again.
        self.assertTrue(self.make()["is_default"])

    def test_there_is_a_limit(self):
        for number in range(MAX_ADDRESSES):
            self.make(name=f"A{number}")

        response = self.add()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Address.objects.count(), MAX_ADDRESSES)

    def test_bad_input_is_rejected(self):
        for field, value in (("pincode", "12345"), ("phone", "call me"), ("city", ""), ("name", "")):
            response = self.add(**{field: value})
            self.assertEqual(response.status_code, 400, field)
            self.assertIn(field, response.data)

        address = self.make()
        self.assertEqual(
            self.client.patch(self.detail(address["id"]), {"pincode": "1"}, format="json").status_code,
            400,
        )
        self.assertEqual(Address.objects.get().pincode, "411001")

    def test_customers_only_reach_their_own_addresses(self):
        mine = self.make()
        self.sign_in(self.other_user)
        theirs = self.make(name="Ben")

        listing = self.client.get(reverse("user-addresses")).data["data"]
        self.assertEqual([a["id"] for a in listing], [theirs["id"]])
        self.assertTrue(listing[0]["is_default"])

        url = self.detail(mine["id"])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"city": "X"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertEqual(Address.objects.get(id=mine["id"]).city, "Pune")

    def test_anonymous_and_admins_are_rejected(self):
        address = self.make()
        admin = StoreAdmin.objects.create(
            client=self.store, email="staff@example.com", name="Staff",
            role=StoreAdmin.Role.ADMIN, status=StoreAdmin.Status.ACTIVE,
        )

        for signed_in in (False, True):
            self.client.credentials()
            if signed_in:
                self.sign_in(admin, "store_admin_id")

            for response in (
                self.client.get(reverse("user-addresses")),
                self.add(),
                self.client.get(self.detail(address["id"])),
                self.client.patch(self.detail(address["id"]), {"city": "X"}, format="json"),
                self.client.delete(self.detail(address["id"])),
            ):
                self.assertEqual(response.status_code, 401)

        self.assertEqual(Address.objects.count(), 1)

    def test_the_database_allows_one_default_per_customer(self):
        self.make()

        with self.assertRaises(IntegrityError), transaction.atomic():
            Address.objects.create(client=self.store, user=self.user, is_default=True, **{
                "name": "x", "phone": "9876543210", "line1": "y", "city": "z", "state": "w", "pincode": "123456",
            })
