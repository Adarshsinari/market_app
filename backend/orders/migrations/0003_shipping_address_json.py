from django.db import migrations, models

OLD = {
    "name": "shipping_name",
    "phone": "shipping_phone",
    "line1": "shipping_address_line1",
    "line2": "shipping_address_line2",
    "city": "shipping_city",
    "state": "shipping_state",
    "pincode": "shipping_pincode",
}


def to_json(apps, schema_editor):
    Order = apps.get_model("orders", "Order")

    for order in Order.objects.all().iterator():
        order.shipping_address = {key: getattr(order, old) for key, old in OLD.items()}
        order.save(update_fields=["shipping_address"])


def to_columns(apps, schema_editor):
    Order = apps.get_model("orders", "Order")

    for order in Order.objects.all().iterator():
        for key, old in OLD.items():
            setattr(order, old, order.shipping_address.get(key, ""))

        order.save(update_fields=list(OLD.values()))


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0002_order_item_image"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="shipping_address",
            field=models.JSONField(default=dict),
        ),
        migrations.RunPython(to_json, to_columns),
    ] + [
        migrations.RemoveField(model_name="order", name=old) for old in OLD.values()
    ]
