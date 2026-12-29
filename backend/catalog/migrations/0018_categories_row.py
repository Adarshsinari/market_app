from django.db import migrations, models

import storefront.models


def move_rows(apps, schema_editor):
    """The place "after the categories" is gone: those rows go to the top, where Categories also sits (first)."""
    Settings = apps.get_model("catalog", "StorefrontSettings")

    for row in Settings.objects.all():
        for column in ("bestsellers", "latest", "custom"):
            value = getattr(row, column)

            if value.get("placement") == "AFTER_CATEGORIES":
                setattr(row, column, {**value, "placement": "TOP"})

        row.save(update_fields=["bestsellers", "latest", "custom"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0017_storefront_settings_json"),
    ]

    operations = [
        migrations.AddField("storefrontsettings", "categories", models.JSONField(default=storefront.models.default_categories)),
        migrations.RunPython(move_rows, migrations.RunPython.noop),
    ]
