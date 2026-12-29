from django.core.cache import cache
from django.urls import reverse

from catalog.models import Product
from orders.test_api import OrderAPITestCase
from users.models import User

from .models import ProductReview


class ReviewBase(OrderAPITestCase):

    def setUp(self):
        super().setUp()
        self.product = self.shirt.product
        self.other_product = self.variant("cap", "20.00", stock=9).product
        self.buy(self.user, self.shirt)

    def buy(self, user, variant):
        cache.clear()  # placing orders is rate limited
        return self.make_order((variant, 1), user=user)

    def mine_url(self, product=None):
        return reverse("store-my-review", args=[(product or self.product).slug])

    def list_url(self, product=None):
        return reverse("store-product-reviews", args=[(product or self.product).slug])

    def review(self, user=None, rating=5, comment="Great", product=None):
        self.as_customer(user)
        return self.client.put(self.mine_url(product), {"rating": rating, "comment": comment}, format="json")

    def public(self, product=None, **params):
        self.client.credentials()
        return self.client.get(self.list_url(product), params)


class ReviewTests(ReviewBase):

    def test_buyer_can_review_and_the_public_sees_it(self):
        response = self.review(rating=4, comment="  Fits well  ")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data["data"]["rating"], response.data["data"]["comment"]), (4, "Fits well"))

        data = self.public().data
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["data"][0]["author"], "Customer")  # asha has no name set
        self.assertEqual(set(data["data"][0]), {"id", "rating", "comment", "author", "created_at"})
        self.assertEqual(data["summary"], {"average": 4.0, "count": 1, "stars": {"5": 0, "4": 1, "3": 0, "2": 0, "1": 0}})

    def test_only_a_first_name_is_shown(self):
        User.objects.filter(id=self.user.id).update(name="Asha Rao")
        self.review()

        self.assertEqual(self.public().data["data"][0]["author"], "Asha")

    def test_only_buyers_can_review(self):
        self.assertEqual(self.review(user=self.other_user).status_code, 403)  # never bought anything
        self.assertEqual(self.review(product=self.other_product).status_code, 403)  # bought a different product
        self.assertFalse(ProductReview.objects.exists())

        mine = self.client.get(self.mine_url(self.other_product)).data["data"]
        self.assertEqual((mine["can_review"], mine["review"]), (False, None))

    def test_cancelled_purchase_does_not_count(self):
        order = self.buy(self.other_user, self.shirt)
        self.as_customer(self.other_user)
        self.client.post(reverse("store-order-cancel", args=[order["number"]]))

        self.assertEqual(self.review(user=self.other_user).status_code, 403)

    def test_one_review_each_and_editing_replaces_it(self):
        self.review(rating=2, comment="Meh")
        self.review(rating=5, comment="Better after a wash")

        self.assertEqual(ProductReview.objects.count(), 1)
        mine = self.client.get(self.mine_url()).data["data"]
        self.assertEqual((mine["can_review"], mine["review"]["rating"]), (True, 5))
        self.assertEqual(self.public().data["summary"]["average"], 5.0)

    def test_bad_input(self):
        for rating in (0, 6, "x", None):
            self.assertEqual(self.review(rating=rating).status_code, 400, rating)
        self.assertEqual(self.review(comment="x" * 1001).status_code, 400)
        self.assertEqual(self.review(comment="").status_code, 200)  # a rating alone is fine

    def test_delete_removes_only_my_review(self):
        self.buy(self.other_user, self.shirt)
        self.review()
        self.review(user=self.other_user, rating=1)

        self.as_customer()
        self.assertEqual(self.client.delete(self.mine_url()).status_code, 200)
        self.assertEqual(self.client.delete(self.mine_url()).status_code, 404)

        self.assertEqual(list(ProductReview.objects.values_list("user_id", flat=True)), [self.other_user.id])

    def test_average_and_distribution(self):
        for user, rating in ((self.other_user, 2),):
            self.buy(user, self.shirt)
            self.review(user=user, rating=rating)
        self.review(user=self.user, rating=5)

        summary = self.public().data["summary"]

        self.assertEqual((summary["average"], summary["count"]), (3.5, 2))
        self.assertEqual(summary["stars"], {"5": 1, "4": 0, "3": 0, "2": 1, "1": 0})

    def test_cards_and_product_page_carry_the_rating(self):
        self.review(rating=4)
        self.client.credentials()

        cards = {c["name"]: c for c in self.client.get(reverse("store-products")).data["data"]}
        detail = self.client.get(reverse("store-product", args=[self.product.slug])).data["data"]

        self.assertEqual((cards["Shirt"]["rating_avg"], cards["Shirt"]["rating_count"]), (4.0, 1))
        self.assertEqual((cards["Cap"]["rating_avg"], cards["Cap"]["rating_count"]), (None, 0))
        self.assertEqual((detail["rating_avg"], detail["rating_count"]), (4.0, 1))

    def test_sort_by_rating(self):
        belt = self.variant("belt", "9.00", stock=5)
        for user, variant, rating in (
            (self.user, self.shirt, 3),
            (self.other_user, self.shirt, 4),
            (self.user, belt, 5),
        ):
            self.buy(user, variant)
            self.review(user=user, rating=rating, product=variant.product)
        self.variant("plain", "5.00")  # never reviewed

        self.client.credentials()
        names = [c["name"] for c in self.client.get(reverse("store-products"), {"ordering": "rating"}).data["data"]]

        # Belt 5.0, then Shirt 3.5, then the unreviewed ones.
        self.assertEqual(names[:2], ["Belt", "Shirt"])
        self.assertEqual(set(names[2:]), {"Cap", "Plain"})

    def test_pages_are_newest_first(self):
        self.buy(self.other_user, self.shirt)
        self.review(user=self.user, comment="first")
        self.review(user=self.other_user, comment="second")

        page = self.public(limit=1)

        self.assertEqual([r["comment"] for r in page.data["data"]], ["second"])
        self.assertEqual(page.data["count"], 2)
        self.assertEqual([r["comment"] for r in self.public(limit=1, offset=1).data["data"]], ["first"])

    def test_signing_in_is_needed_to_write_and_the_product_must_be_visible(self):
        self.client.credentials()
        self.assertEqual(self.client.get(self.mine_url()).status_code, 401)
        self.assertEqual(self.client.put(self.mine_url(), {"rating": 5}, format="json").status_code, 401)

        Product.objects.filter(id=self.product.id).update(status="ARCHIVED")
        self.assertEqual(self.public().status_code, 404)
        self.assertEqual(self.review().status_code, 404)

    def test_writing_is_rate_limited(self):
        statuses = [self.review(rating=3 + i % 3).status_code for i in range(22)]

        self.assertIn(429, statuses)


class AdminReviewTests(ReviewBase):
    """Moderation: the admin hides and shows reviews; hidden ones disappear from the shop."""

    def setUp(self):
        super().setUp()
        self.buy(self.other_user, self.shirt)
        self.review(user=self.user, rating=5, comment="Lovely shirt")
        self.review(user=self.other_user, rating=1, comment="Too small")
        self.as_admin()

    def ids(self, **params):
        return [r["comment"] for r in self.client.get(reverse("admin-reviews"), params).data["data"]]

    def test_list_filters_and_details(self):
        row = self.client.get(reverse("admin-reviews")).data["data"][0]

        self.assertEqual(row["product"]["name"], "Shirt")
        self.assertEqual(row["customer"]["email"], "ben@example.com")
        self.assertEqual(self.ids(rating=5), ["Lovely shirt"])
        self.assertEqual(self.ids(q="small"), ["Too small"])
        self.assertEqual(self.ids(q="ben@"), ["Too small"])
        self.assertEqual(self.ids(status="INACTIVE"), [])
        self.assertEqual(self.client.get(reverse("admin-reviews"), {"rating": 9}).status_code, 400)

    def test_hide_removes_it_from_the_shop_and_the_average(self):
        review = ProductReview.objects.get(comment="Too small")

        response = self.client.patch(reverse("admin-review", args=[review.id]), {"status": "INACTIVE"}, format="json")

        self.assertEqual(response.data["data"]["status"], "INACTIVE")
        shop = self.public().data
        self.assertEqual([r["comment"] for r in shop["data"]], ["Lovely shirt"])
        self.assertEqual((shop["summary"]["average"], shop["summary"]["count"]), (5.0, 1))
        self.as_admin()
        self.assertEqual(self.ids(status="INACTIVE"), ["Too small"])  # still there for the admin

    def test_editing_does_not_unhide_and_it_can_be_shown_again(self):
        review = ProductReview.objects.get(comment="Too small")
        self.client.patch(reverse("admin-review", args=[review.id]), {"status": "INACTIVE"}, format="json")

        self.review(user=self.other_user, rating=2, comment="Still small")
        self.assertEqual(ProductReview.objects.get(id=review.id).status, "INACTIVE")
        self.assertEqual(self.public().data["count"], 1)

        self.as_admin()
        self.client.patch(reverse("admin-review", args=[review.id]), {"status": "ACTIVE"}, format="json")
        self.assertEqual(self.public().data["count"], 2)

    def test_admin_only_and_own_store_only(self):
        other_review = ProductReview.objects.create(
            client=self.other_store,
            product=Product.objects.create(
                client=self.other_store,
                category=self.category.__class__.objects.create(client=self.other_store, name="O", slug="o"),
                name="Theirs", slug="theirs", status="ACTIVE",
            ),
            user=User.objects.create(client=self.other_store, email="z@example.com", status="ACTIVE"),
            rating=3,
        )
        self.as_admin()

        self.assertEqual(self.client.patch(reverse("admin-review", args=[other_review.id]), {"status": "INACTIVE"}, format="json").status_code, 404)
        self.assertNotIn(other_review.id, [r["id"] for r in self.client.get(reverse("admin-reviews")).data["data"]])
        self.assertEqual(self.client.patch(reverse("admin-review", args=[1]), {"status": "NOPE"}, format="json").status_code, 400)

        self.as_customer()
        self.assertEqual(self.client.get(reverse("admin-reviews")).status_code, 401)
