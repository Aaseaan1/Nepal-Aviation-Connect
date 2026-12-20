from django.db import migrations
from django.utils import timezone


AIRPORT_WEATHER = [
    ('BDP', '27.00', 'Light rain', '7.00', '4.00', '85.00'),
    ('BHR', '25.00', 'Partly cloudy', '7.00', '7.00', '66.00'),
    ('BIR', '28.00', 'Mist', '5.00', '5.00', '80.00'),
    ('BWA', '26.50', 'Hazy', '6.00', '6.00', '70.00'),
    ('DHI', '25.50', 'Partly cloudy', '9.00', '7.00', '68.00'),
    ('JKR', '24.50', 'Clear sky', '4.00', '9.00', '62.00'),
    ('JMO', '14.00', 'Windy', '25.00', '3.00', '55.00'),
    ('KTM', '22.50', 'Partly cloudy', '10.00', '8.00', '65.00'),
    ('LUA', '12.00', 'Cloudy', '15.00', '6.00', '75.00'),
    ('XMG', '23.00', 'Clear sky', '5.00', '10.00', '58.00'),
    ('KEP', '27.50', 'Hazy', '6.00', '6.00', '72.00'),
    ('PHH', '24.00', 'Clear sky', '8.00', '10.00', '60.00'),
    ('RJB', '29.00', 'Mist', '4.00', '5.00', '82.00'),
    ('SIF', '26.00', 'Partly cloudy', '8.00', '8.00', '64.00'),
    ('SKH', '21.00', 'Clear sky', '7.00', '9.00', '59.00'),
    ('TMI', '25.00', 'Mist', '5.00', '5.00', '78.00'),
]


def seed_airport_weather(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    AirportWeather = apps.get_model('aviation', 'AirportWeather')
    now = timezone.now()
    for iata_code, temperature, condition, wind_speed, visibility, humidity in AIRPORT_WEATHER:
        airport = Airport.objects.filter(iata_code=iata_code).first()
        if airport and not AirportWeather.objects.filter(airport=airport).exists():
            AirportWeather.objects.create(
                airport=airport,
                temperature=temperature,
                weather_condition=condition,
                wind_speed=wind_speed,
                visibility=visibility,
                humidity=humidity,
                recorded_at=now,
            )


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0021_shree_dash8_q400_routes'),
    ]

    operations = [
        migrations.RunPython(seed_airport_weather, migrations.RunPython.noop),
    ]
