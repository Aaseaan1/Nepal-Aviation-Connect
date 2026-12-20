from django.db import migrations


TRIBHUVAN_EMAIL = 'tia_cao@caanepal.gov.np'


def set_tribhuvan_email(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    airports.filter(iata_code='KTM').update(email=TRIBHUVAN_EMAIL)


def unset_tribhuvan_email(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    airports.filter(iata_code='KTM', email=TRIBHUVAN_EMAIL).update(email='')


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0008_airport_icao_code'),
    ]

    operations = [
        migrations.RunPython(set_tribhuvan_email, unset_tribhuvan_email),
    ]
