from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Rename User.client_id to User.client. The column stays "client_id".
    The unique constraints name the field, so they are recreated around the rename.
    """

    dependencies = [
        ("users", "0004_remove_user_password"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="user",
            name="users_client_id_email_unique",
        ),
        migrations.RemoveConstraint(
            model_name="user",
            name="users_client_id_phone_unique",
        ),
        migrations.RenameField(
            model_name="user",
            old_name="client_id",
            new_name="client",
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=("client", "email"),
                name="users_client_id_email_unique",
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=("client", "phone_number"),
                name="users_client_id_phone_unique",
            ),
        ),
    ]
