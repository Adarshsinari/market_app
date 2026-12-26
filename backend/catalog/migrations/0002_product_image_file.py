import catalog.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0001_initial'),
    ]

    operations = [
        # No API created image rows before this, so nothing is copied over.
        migrations.RemoveField(
            model_name='productimage',
            name='url',
        ),
        migrations.AddField(
            model_name='productimage',
            name='image',
            field=models.ImageField(default='', max_length=500, upload_to=catalog.models.product_image_path),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='productimage',
            name='status',
            field=models.CharField(choices=[('ACTIVE', 'Active'), ('INACTIVE', 'Inactive')], default='ACTIVE', max_length=10),
        ),
    ]
