from django.db import migrations


INITIAL_AIRPORTS = [
    {
        'name': 'Tribhuvan International Airport',
        'iata_code': 'KTM',
        'location': 'Kathmandu, Bagmati Province',
        'description': 'Airport serving Kathmandu and the surrounding valley.',
    },
    {
        'name': 'Pokhara International Airport',
        'iata_code': 'PKR',
        'location': 'Pokhara, Gandaki Province',
        'description': 'Airport serving Pokhara and nearby destinations.',
    },
    {
        'name': 'Gautam Buddha International Airport',
        'iata_code': 'BWA',
        'location': 'Bhairahawa (Siddharthanagar), Lumbini Province',
        'description': 'Airport serving Bhairahawa and the surrounding area.',
    },
]


def add_initial_airports(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    for airport in INITIAL_AIRPORTS:
        if not airports.filter(iata_code=airport['iata_code']).exists():
            airports.create(**airport)


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(add_initial_airports, migrations.RunPython.noop),
    ]
