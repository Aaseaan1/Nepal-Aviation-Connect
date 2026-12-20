from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0005_alter_passengermessage_options'),
    ]

    operations = [
        migrations.AddField(
            model_name='passengermessage',
            name='inquiry',
            field=models.CharField(default='', max_length=150),
            preserve_default=False,
        ),
    ]
