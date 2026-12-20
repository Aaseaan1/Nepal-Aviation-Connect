from django.db import migrations


ADDITIONAL_AIRPORTS = [
    {
        'name': 'Bhadrapur Airport',
        'iata_code': 'BDP',
        'icao_code': 'VNCG',
        'location': 'Bhadrapur, Koshi Province',
        'description': 'Airport serving Bhadrapur and eastern Nepal.',
        'country': 'Nepal',
        'latitude': '26.570560',
        'longitude': '88.079440',
    },
    {
        'name': 'Bharatpur Airport',
        'iata_code': 'BHR',
        'icao_code': 'VNBP',
        'location': 'Bharatpur, Bagmati Province',
        'description': 'Airport serving Bharatpur and the Chitwan area.',
        'country': 'Nepal',
        'latitude': '27.678056',
        'longitude': '84.429444',
    },
    {
        'name': 'Biratnagar Airport',
        'iata_code': 'BIR',
        'icao_code': 'VNVT',
        'location': 'Biratnagar, Koshi Province',
        'description': 'Airport serving Biratnagar and eastern Nepal.',
        'country': 'Nepal',
        'email': 'biratnagar_cao@caanepal.gov.np',
        'latitude': '26.481500',
        'longitude': '87.264000',
    },
    {
        'name': 'Dhangadhi Airport',
        'iata_code': 'DHI',
        'icao_code': 'VNDH',
        'location': 'Dhangadhi, Sudurpashchim Province',
        'description': 'Airport serving Dhangadhi and western Nepal.',
        'country': 'Nepal',
        'latitude': '28.753330',
        'longitude': '80.581940',
    },
    {
        'name': 'Janakpur Airport',
        'iata_code': 'JKR',
        'icao_code': 'VNJP',
        'location': 'Janakpur, Madhesh Province',
        'description': 'Airport serving Janakpur and surrounding communities.',
        'country': 'Nepal',
        'latitude': '26.708800',
        'longitude': '85.922400',
    },
    {
        'name': 'Nepalgunj Airport',
        'iata_code': 'KEP',
        'icao_code': 'VNNG',
        'location': 'Nepalgunj, Lumbini Province',
        'description': 'Airport serving Nepalgunj and western Nepal.',
        'country': 'Nepal',
        'email': 'nepalgunj_cao@caanepal.gov.np',
        'latitude': '28.103600',
        'longitude': '81.667000',
    },
]


def add_nepal_airports(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    for airport in ADDITIONAL_AIRPORTS:
        code = airport['iata_code']
        airports.get_or_create(iata_code=code, defaults=airport)


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0010_correct_pokhara_airport_codes'),
    ]

    operations = [
        migrations.RunPython(add_nepal_airports, migrations.RunPython.noop),
    ]
