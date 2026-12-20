from django.db import migrations


AIRCRAFT_BY_AIRLINE = {
    'Buddha Air': 'ATR 72-500',
    'Yeti Airlines': 'ATR 72-500',
    'Shree Airlines': 'Bombardier CRJ-200',
    'Nepal Airlines': 'Airbus A320',
    'Himalaya Airlines': 'Airbus A320',
    'Qatar Airways': 'Airbus A350-900',
    'Air India': 'Airbus A320',
    'IndiGo': 'Airbus A320neo',
    'Turkish Airlines': 'Airbus A350-900',
    'Emirates': 'Boeing 777-300ER',
}


def backfill_aircraft_types(apps, schema_editor):
    Flight = apps.get_model('aviation', 'Flight')
    flights_to_update = []
    for flight in Flight.objects.filter(aircraft_type='').iterator():
        aircraft_type = AIRCRAFT_BY_AIRLINE.get(flight.airline)
        if aircraft_type:
            flight.aircraft_type = aircraft_type
            flights_to_update.append(flight)
    if flights_to_update:
        Flight.objects.bulk_update(flights_to_update, ['aircraft_type'])


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0019_passengermessage_subject_status'),
    ]

    operations = [
        migrations.RunPython(backfill_aircraft_types, migrations.RunPython.noop),
    ]
