import hashlib
from decimal import Decimal
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from catalog.category_image_services import CategoryImageService
from catalog.models import Category, Product
from catalog.product_image_services import ImageService
from catalog.product_services import ProductService
from catalog.services import CategoryService
from reviews.services import ReviewService
from storefront.banner_services import MAX_ACTIVE_BANNERS, BannerService
from storefront.models import Banner
from clients.models import Client
from orders.models import Order
from orders.services import OrderService
from users.models import Address, User

# (parent, name). Existing categories with the same name are reused, never changed.
CATEGORIES = [
    (None, "Men"), ("Men", "Jeans"), ("Men", "Jackets"), ("Men", "Hoodies"),
    (None, "Women"), ("Women", "Tops"),
    (None, "Kids"), ("Kids", "Boys"), ("Kids", "Girls"),
    (None, "Footwear"), ("Footwear", "Sneakers"), ("Footwear", "Sandals"),
    (None, "Accessories"), ("Accessories", "Bags"), ("Accessories", "Watches"),
]

SIZES = ["S", "M", "L", "XL"]
SHOE_SIZES = ["7", "8", "9", "10"]

# name, category, price, compare-at price (a sale), options, stock for each option value, description
PRODUCTS = [
    ("Slim Fit Blue Jeans", "Jeans", "1499", "1999", ("size", ["30", "32", "34"]), [12, 8, 3], "Stretch denim with a slim fit. Easy to pair with a shirt or tee."),
    ("Classic Black Jeans", "Jeans", "1699", None, ("size", ["30", "32", "34"]), [10, 10, 5], "Dark, clean and comfortable for every day."),
    ("Bomber Jacket", "Jackets", "3299", "3999", ("size", SIZES), [4, 6, 6, 2], "Lightweight bomber with ribbed cuffs and a zip front."),
    ("Denim Jacket", "Jackets", "2799", None, ("size", SIZES), [5, 7, 3, 0], "A washed denim jacket that goes with everything."),
    ("Pullover Hoodie", "Hoodies", "1299", "1599", ("size", SIZES), [15, 20, 12, 8], "Soft fleece hoodie with a kangaroo pocket."),
    ("Zip Hoodie Grey", "Hoodies", "1499", None, ("size", SIZES), [9, 9, 9, 9], "Full zip hoodie in a heathered grey."),
    ("Floral Summer Top", "Tops", "799", "999", ("size", SIZES), [10, 12, 8, 4], "Breezy cotton top with a small floral print."),
    ("Ribbed Knit Top", "Tops", "899", None, ("colour", ["Cream", "Black", "Rust"]), [6, 6, 2], "A fitted ribbed knit in three colours."),
    ("Boys Graphic Tee", "Boys", "499", "699", ("size", ["6-7", "8-9", "10-11"]), [14, 14, 10], "Soft cotton tee with a printed graphic."),
    ("Boys Cargo Shorts", "Boys", "699", None, ("size", ["6-7", "8-9", "10-11"]), [8, 8, 8], "Hard wearing shorts with side pockets."),
    ("Girls Party Frock", "Girls", "1199", "1499", ("size", ["4-5", "6-7", "8-9"]), [5, 5, 3], "A twirly frock for parties and festivals."),
    ("Girls Leggings Pack", "Girls", "599", None, ("size", ["4-5", "6-7", "8-9"]), [20, 20, 20], "Pack of two stretch leggings."),
    ("Canvas Sneakers", "Sneakers", "1799", "2199", ("size", SHOE_SIZES), [6, 9, 9, 4], "Everyday low top canvas sneakers."),
    ("Running Shoes", "Sneakers", "3499", None, ("size", SHOE_SIZES), [3, 5, 5, 2], "Cushioned running shoes with a breathable mesh upper."),
    ("Leather Sandals", "Sandals", "1399", None, ("size", SHOE_SIZES), [4, 6, 6, 3], "Handstitched leather sandals with a soft footbed."),
    ("Everyday Backpack", "Bags", "1999", "2499", ("colour", ["Black", "Navy", "Olive"]), [10, 7, 4], "Water resistant 20 litre backpack with a laptop sleeve."),
    ("Canvas Tote Bag", "Bags", "599", None, ("colour", ["Natural", "Black"]), [25, 25], "A sturdy canvas tote for books and groceries."),
    ("Analog Watch Steel", "Watches", "4999", "5999", ("colour", ["Silver", "Gold"]), [5, 3], "Stainless steel watch with a sapphire effect glass."),
    ("Minimal Leather Watch", "Watches", "2999", None, ("colour", ["Brown", "Black"]), [0, 0], "A slim watch on a leather strap. Currently sold out."),
    ("Cotton Oxford Shirt", "Men", "1199", "1499", ("size", SIZES), [11, 14, 9, 5], "A crisp oxford shirt in pure cotton."),
]

CUSTOMERS = [
    ("Aarav Mehta", "demo.aarav@example.com", "9810000001", ("Mumbai", "Maharashtra", "400001")),
    ("Diya Nair", "demo.diya@example.com", "9810000002", ("Kochi", "Kerala", "682001")),
    ("Kabir Singh", "demo.kabir@example.com", "9810000003", ("Delhi", "Delhi", "110001")),
    ("Meera Iyer", "demo.meera@example.com", "9810000004", ("Chennai", "Tamil Nadu", "600001")),
    ("Rohan Das", "demo.rohan@example.com", "9810000005", ("Kolkata", "West Bengal", "700001")),
]

BANNERS = [
    ("Season sale", "Up to 40% off on jackets, jeans and more", "Shop the sale", "/products?ordering=price_asc"),
    ("New in footwear", "Fresh sneakers and sandals for every day", "See footwear", "/c/footwear"),
]


def colour_for(text, lightness=1.0):
    digest = hashlib.sha256(text.encode()).digest()
    return tuple(int((60 + digest[i] % 150) * lightness) for i in range(3))


def picture(title, subtitle, size):
    """A plain gradient with the name on it, as a PNG file."""
    width, height = size
    top, bottom = colour_for(title), colour_for(title, 0.55)
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)

    for y in range(height):
        mix = y / height
        draw.line([(0, y), (width, y)], fill=tuple(int(a + (b - a) * mix) for a, b in zip(top, bottom)))

    big = ImageFont.load_default(size=max(24, width // 16))
    small = ImageFont.load_default(size=max(16, width // 30))
    draw.text((width * 0.06, height * 0.62), title, font=big, fill="white")
    draw.text((width * 0.06, height * 0.62 + width // 12), subtitle, font=small, fill=(255, 255, 255, 200))

    buffer = BytesIO()
    image.save(buffer, format="PNG")

    return ContentFile(buffer.getvalue(), name="demo.png")


class Command(BaseCommand):
    help = (
        "Add demo categories, products, pictures, banners, customers and orders to a store. "
        "Safe to run again: anything that already exists is skipped."
    )

    def add_arguments(self, parser):
        parser.add_argument("--client", type=int, required=True, help="Client id")
        parser.add_argument("--no-orders", action="store_true", help="Skip the demo customers and orders")

    def handle(self, *args, **options):
        client = Client.objects.filter(id=options["client"]).first()

        if not client:
            raise CommandError(f"Client {options['client']} does not exist.")

        categories = self.categories(client)
        self.products(client, categories)
        self.banners(client)

        if not options["no_orders"]:
            self.orders(client)
            self.reviews(client)

        self.stdout.write(self.style.SUCCESS(f"Demo data is ready for {client.name} ({client.domain})."))

    def categories(self, client):
        found = {}

        for parent, name in CATEGORIES:
            category = Category.objects.filter(client=client, name=name, parent__name=parent).first()

            if not category:
                data = {"name": name, "parent_id": found[parent].id if parent else None}
                category = CategoryService.create(client, data)
                self.stdout.write(f"  category {name}")

            if not category.image and parent is None:
                CategoryImageService.set(client, category.id, picture(name, "Shop the collection", (800, 600)))

            found[name] = category

        return found

    def products(self, client, categories):
        created = 0

        for name, category, price, compare, (option, values), stock, description in PRODUCTS:
            if Product.objects.filter(client=client, name=name).exists():
                continue

            variants = [
                {
                    "sku": f"DEMO-{slugify(name).upper()[:24]}-{value.upper()}",
                    "options": {option: value},
                    "price": Decimal(price),
                    "compare_at_price": Decimal(compare) if compare else None,
                    "stock_quantity": quantity,
                }
                for value, quantity in zip(values, stock)
            ]
            product = ProductService.create(
                client,
                {
                    "name": name,
                    "description": description,
                    "category": categories[category],
                    "status": Product.Status.ACTIVE,
                },
                variants,
            )

            for position, shade in enumerate(("front", "side")):
                ImageService.create(
                    client, product.id,
                    {"image": picture(name, f"{category} · {shade}", (800, 800)), "sort_order": position},
                )

            created += 1

        self.stdout.write(f"  {created} new products")

    def banners(self, client):
        for title, subtitle, button, link in BANNERS:
            if Banner.objects.filter(client=client, title=title).exists():
                continue

            if BannerService.active(client).count() >= MAX_ACTIVE_BANNERS:
                break

            BannerService.create(
                client,
                {
                    "title": title, "subtitle": subtitle, "button_label": button, "link": link,
                    "image": picture(title, subtitle, (1600, 600)),
                },
            )
            self.stdout.write(f"  banner {title}")

    def orders(self, client):
        if User.objects.filter(client=client, email__startswith="demo.").exists():
            self.stdout.write("  demo customers already exist, no new orders")
            return

        variants = [
            variant
            for product in Product.objects.filter(client=client, name__in=[p[0] for p in PRODUCTS])
            for variant in product.variants.filter(stock_quantity__gte=3)
        ]

        if len(variants) < 6:
            return

        # Each customer gets one or two orders; later ones move further along.
        journeys = [["PLACED"], ["PLACED", "CONFIRMED"], ["PLACED", "CONFIRMED", "SHIPPED"],
                    ["PLACED", "CONFIRMED", "SHIPPED", "DELIVERED"], ["CANCELLED"], ["PLACED"],
                    ["PLACED", "CONFIRMED", "SHIPPED", "DELIVERED"], ["PLACED", "CONFIRMED"]]

        for index, (name, email, phone, (city, state, pincode)) in enumerate(CUSTOMERS):
            user = User.objects.create(
                client=client, name=name, email=email, phone_number=phone, status=User.Status.ACTIVE
            )
            address = Address.objects.create(
                client=client, user=user, name=name, phone=phone, line1=f"{10 + index} Park Street",
                city=city, state=state, pincode=pincode, is_default=True,
            )
            shipping = {
                "shipping_name": name, "shipping_phone": phone,
                "shipping_address_line1": address.line1, "shipping_address_line2": "",
                "shipping_city": city, "shipping_state": state, "shipping_pincode": pincode,
            }

            for round_ in range(2 if index % 2 == 0 else 1):
                journey = journeys[(index * 2 + round_) % len(journeys)]
                picks = [variants[(index * 3 + round_ + step) % len(variants)] for step in range(2)]
                lines = [{"variant_id": variant.id, "quantity": 1 + (index + step) % 2} for step, variant in enumerate(picks)]

                order = OrderService.place(client, user, lines, shipping)

                if journey == ["CANCELLED"]:
                    OrderService.cancel(client, order.number)
                    continue

                for step in journey[1:]:
                    OrderService.advance(client, order.number, step)

                if journey[-1] == "DELIVERED":
                    OrderService.mark_paid(client, order.number)

        self.stdout.write(f"  {Order.objects.filter(client=client).count()} orders in total")

    def reviews(self, client):
        """Each demo customer reviews what they bought (cancelled orders excluded). Running again rewrites the same reviews."""
        from orders.models import OrderItem

        comments = [
            (5, "Excellent quality and it fits perfectly. Delivery was quick too."),
            (4, "Good value for the price. The colour is slightly different from the picture."),
            (5, "Love it! I have already ordered another one for my brother."),
            (3, "Decent, but the stitching could be better."),
            (4, "Comfortable and looks great. Would buy again."),
            (2, "Smaller than expected, so I had to exchange it."),
        ]

        items = (
            OrderItem.objects.filter(client=client, order__user__email__startswith="demo.", variant__isnull=False)
            .exclude(order__status=Order.Status.CANCELLED)
            .select_related("order__user", "variant__product")
            .order_by("id")
        )

        for index, item in enumerate(items):
            rating, comment = comments[index % len(comments)]
            # Every fourth review is a rating only.
            ReviewService.save(client, item.order.user, item.variant.product, rating, comment if index % 4 else "")

        self.stdout.write(f"  {len(items)} reviews written")
