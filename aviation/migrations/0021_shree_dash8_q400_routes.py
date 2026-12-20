from django.db import migrations
from django.db.models import Q


def assign_shree_aircraft_by_route(apps, schema_editor):
    Flight = apps.get_model('aviation', 'Flight')
    shree_flights = Flight.objects.filter(airline='Shree Airlines')
    shree_flights.filter(
        Q(origin__iata_code='PHH') | Q(destination__iata_code='PHH')
    ).update(aircraft_type='Bombardier Dash 8 Q400')
    shree_flights.exclude(
        Q(origin__iata_code='PHH') | Q(destination__iata_code='PHH')
    ).update(aircraft_type='Bombardier CRJ-200')


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0020_backfill_aircraft_types'),
    ]

    operations = [
        migrations.RunPython(assign_shree_aircraft_by_route, migrations.RunPython.noop),
    ]
