from django.db import migrations, models

import storefront.models

# New key -> old column
GENERAL = {
    "background_color": "background_color",
    "surface_color": "surface_color",
    "text_color": "text_color",
    "button_color": "accent_color",
    "categories_color": "categories_color",
}

ROWS = {
    "bestsellers": {
        "enabled": "bestsellers_enabled", "placement": "bestsellers_placement",
        "title": "bestsellers_title", "color": "bestsellers_color",
    },
    "latest": {
        "enabled": "latest_enabled", "placement": "latest_placement", "title": "latest_title",
        "color": "latest_color", "count": "latest_count",
    },
    "custom": {"enabled": "custom_enabled", "placement": "custom_placement", "title": "custom_title"},
}

RENAMES = {
    "background_color2": "gradient_bg_color",
    "gradient_direction": "gradient_bg_direction",
    "gradient_enabled": "gradient_bg_enabled",
    "sections_enabled": "sections_bg_enabled",
}


def to_json(apps, schema_editor):
    Settings = apps.get_model("catalog", "StorefrontSettings")

    for row in Settings.objects.all():
        row.general = {key: getattr(row, old) for key, old in GENERAL.items()}

        for column, keys in ROWS.items():
            value = {key: getattr(row, old) for key, old in keys.items()}
            value.setdefault("color", "")
            setattr(row, column, value)

        row.save(update_fields=["general", "bestsellers", "latest", "custom"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0016_home_sections"),
    ]

    operations = (
        [
            migrations.AddField("storefrontsettings", "general", models.JSONField(default=storefront.models.default_general)),
            migrations.AddField("storefrontsettings", "bestsellers", models.JSONField(default=storefront.models.default_bestsellers)),
            migrations.AddField("storefrontsettings", "latest", models.JSONField(default=storefront.models.default_latest)),
            migrations.AddField("storefrontsettings", "custom", models.JSONField(default=storefront.models.default_custom)),
            migrations.RunPython(to_json, migrations.RunPython.noop),
        ]
        + [migrations.RemoveField("storefrontsettings", old) for old in GENERAL.values()]
        + [migrations.RemoveField("storefrontsettings", old) for keys in ROWS.values() for old in keys.values()]
        + [migrations.RenameField("storefrontsettings", old, new) for old, new in RENAMES.items()]
    )
