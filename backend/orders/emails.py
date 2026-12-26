import logging
from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def format_rupees(amount) -> str:
    """₹1,50,000.00: the last three digits, then groups of two."""

    whole, fraction = f"{Decimal(amount):.2f}".split(".")

    head, tail = whole[:-3], whole[-3:]
    groups = []

    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]

    if head:
        groups.insert(0, head)

    return f"₹{','.join(groups + [tail])}.{fraction}"


def _items(order) -> str:

    lines = []

    for item in order.items.all():
        options = ", ".join(f"{name}: {value}" for name, value in item.options.items())
        name = f"{item.product_name} ({options})" if options else item.product_name
        lines.append(f"  {name} x {item.quantity}  {format_rupees(item.line_total)}")

    return "\n".join(lines)


def _address(order) -> str:

    lines = [
        order.shipping_name,
        order.shipping_address_line1,
        order.shipping_address_line2,
        f"{order.shipping_city}, {order.shipping_state} {order.shipping_pincode}",
        f"Phone: {order.shipping_phone}",
    ]

    return "\n".join(f"  {line}" for line in lines if line)


def send_order_email(order, event: str) -> bool:
    """
    Email the customer that their order was placed ("placed") or cancelled
    ("cancelled"). Uses the same mail setup as the login codes.

    The order is already saved, so a failure here is logged and never raised:
    it must not undo or fail an order.

    Returns True if the email was handed to the mail backend.
    """

    email = order.user.email

    if not email:
        # Customers who signed up with a phone number have nowhere to send it.
        return False

    store = order.client.name

    if event == "placed":
        subject = f"Your order {order.reference} has been placed"
        intro = f"Thank you for shopping with {store}! We have received your order."
        outro = (
            "You pay in cash when the order is delivered. "
            "You can cancel it from your orders page until it ships."
        )
    elif event == "cancelled":
        subject = f"Your order {order.reference} has been cancelled"
        intro = f"Your order {order.reference} with {store} has been cancelled."
        outro = (
            "If you did not ask for this, please contact the store. "
            "Nothing needs to be paid for a cancelled order."
        )
    else:
        raise ValueError(f"Unknown order email: {event}")

    message = f"""
Hello,

{intro}

Order: {order.reference}

Items:
{_items(order)}

Total: {format_rupees(order.total)} (cash on delivery)

Delivering to:
{_address(order)}

{outro}

Regards,
{store}
"""

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        return True

    except Exception:
        logger.exception("Failed to send the %s email for order %s", event, order.reference)
        return False
