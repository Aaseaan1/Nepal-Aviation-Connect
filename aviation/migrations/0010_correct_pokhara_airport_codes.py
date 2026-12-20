from django.db import migrations


POKHARA_AIRPORT_NAME = 'Pokhara International Airport'


def correct_pokhara_codes(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    airports.filter(name=POKHARA_AIRPORT_NAME).update(iata_code='PHH', icao_code='VNPR')


def restore_pokhara_codes(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    airports.filter(
        name=POKHARA_AIRPORT_NAME,
        iata_code='PHH',
        icao_code='VNPR',
    ).update(iata_code='PKR', icao_code='')


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0009_set_tribhuvan_airport_email'),
    ]

    operations = [
        migrations.RunPython(correct_pokhara_codes, restore_pokhara_codes),
    ]
