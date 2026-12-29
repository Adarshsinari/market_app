from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0018_categories_row"),
    ]

    operations = [
        migrations.AddField(
            model_name="category",
            name="tile_position",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
