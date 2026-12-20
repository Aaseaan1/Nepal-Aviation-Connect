from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0006_passengermessage_inquiry'),
    ]

    operations = [
        migrations.AddField(
            model_name='flight',
            name='gate',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
    ]
