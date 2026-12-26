from django.db import migrations, models
from django.db.models import Q, Value


def to_admin(apps, schema_editor):
    # OWNER and STAFF both become ADMIN. A client with several of them makes
    # the constraint below fail, so fix those by hand before migrating.
    apps.get_model("store_admins", "StoreAdmin").objects.filter(
        role__in=["OWNER", "STAFF"]
    ).update(role="ADMIN")


def to_owner(apps, schema_editor):
    apps.get_model("store_admins", "StoreAdmin").objects.filter(
        role__in=["ADMIN", "SUPER_USER"]
    ).update(role="OWNER")


class Migration(migrations.Migration):

    dependencies = [
        ("store_admins", "0004_alter_storeadmin_role"),
    ]

    operations = [
        migrations.AlterField(
            model_name="storeadmin",
            name="role",
            field=models.CharField(
                choices=[("SUPER_USER", "Super User"), ("ADMIN", "Admin")],
                max_length=20,
            ),
        ),
        migrations.RunPython(to_admin, to_owner),
        migrations.AddConstraint(
            model_name="storeadmin",
            constraint=models.UniqueConstraint(
                fields=("client",),
                condition=Q(role="ADMIN"),
                name="store_admins_one_admin_per_client",
            ),
        ),
        migrations.AddConstraint(
            model_name="storeadmin",
            constraint=models.UniqueConstraint(
                Value(1),
                condition=Q(role="SUPER_USER"),
                name="store_admins_one_super_user",
            ),
        ),
    ]
