from django.db import migrations


ADDITIONAL_AIRPORTS = [
    ('Bajura Airport', 'BJU', 'VNBR', 'Bajura, Sudurpashchim Province', '29.502001', '81.668999', 'Airport serving Bajura District.'),
    ('Bhojpur Airport', 'BHP', 'VNBJ', 'Bhojpur, Koshi Province', '27.147400', '87.050797', 'Airport serving Bhojpur District.'),
    ('Dang Airport', 'DNP', 'VNDG', 'Tulsipur, Lumbini Province', '28.111099', '82.294197', 'Airport serving the Dang area.'),
    ('Dolpa (Juphal) Airport', 'DOP', 'VNDP', 'Juphal, Karnali Province', '28.985659', '82.818703', 'Airport serving Dolpa District.'),
    ('Falgunanda Sukilumba Airport', '', 'VNFN', 'Ilam, Koshi Province', '26.877500', '87.905278', 'Airport serving Ilam District.'),
    ('Gulmi Resunga Airport', '', 'VNRG', 'Resunga, Lumbini Province', '28.021550', '83.255667', 'Airport serving Gulmi District.'),
    ('Jomsom Airport', 'JMO', 'VNJS', 'Jomsom, Gandaki Province', '28.780426', '83.723000', 'Airport serving Mustang District.'),
    ('Jumla Airport', 'JUM', 'VNJL', 'Chandannath, Karnali Province', '29.274200', '82.193298', 'Airport serving Jumla District.'),
    ('Khanidanda Airport', '', 'VNKD', 'Diktel, Koshi Province', '27.181170', '86.771850', 'Airport serving Khotang District.'),
    ('Phaplu Airport', 'PPL', 'VNPL', 'Phaplu, Koshi Province', '27.517752', '86.585019', 'Airport serving Solukhumbu District.'),
    ('Rajbiraj Airport', 'RJB', 'VNRB', 'Rajbiraj, Madhesh Province', '26.510066', '86.733902', 'Airport serving Saptari District.'),
    ('Ramechhap Airport', 'RHP', 'VNRC', 'Manthali, Bagmati Province', '27.393999', '86.061401', 'Airport serving Ramechhap District.'),
    ('Rara Airport (Talcha)', '', 'VNRR', 'Talcha, Karnali Province', '29.521100', '82.146800', 'Airport serving the Rara region.'),
    ('Rumjatar Airport', 'RUM', 'VNRT', 'Rumjatar, Koshi Province', '27.303499', '86.550400', 'Airport serving Okhaldhunga District.'),
    ('Pokhara Airport', 'PKR', 'VNPK', 'Pokhara, Gandaki Province', '28.200621', '83.981203', 'Older Pokhara airfield, distinct from Pokhara International Airport.'),
    ('Simara Airport', 'SIF', 'VNSI', 'Jitpur Simara, Madhesh Province', '27.159803', '84.980021', 'Airport serving Bara District.'),
    ('Surkhet Airport', 'SKH', 'VNSK', 'Birendranagar, Karnali Province', '28.586000', '81.636002', 'Airport serving Surkhet District.'),
    ('Rukum Salle Airport', '', 'VNSL', 'Musikot, Karnali Province', '28.636161', '82.450180', 'Airport serving Western Rukum.'),
    ('Simikot Airport', 'IMK', 'VNST', 'Simikot, Karnali Province', '29.971100', '81.818901', 'Airport serving Humla District.'),
    ('Tumlingtar Airport', 'TMI', 'VNTR', 'Tumlingtar, Koshi Province', '27.315001', '87.193298', 'Airport serving Sankhuwasabha District.'),
    ('Tenzing-Hillary Airport', 'LUA', 'VNLK', 'Lukla, Koshi Province', '27.686768', '86.729479', 'Airport serving Lukla and the Everest region.'),
    ('Taplejung Airport', 'TPJ', 'VNTJ', 'Taplejung, Koshi Province', '27.350900', '87.695250', 'Airport serving Taplejung District.'),
    ('Thamkharka Airport', '', 'VNTH', 'Khotang Bazar, Koshi Province', '27.047870', '86.858022', 'Airport serving Khotang District.'),
    ('Baglung Airport', 'BGL', 'VNBL', 'Baglung, Gandaki Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Baitadi Airport', 'BIT', 'VNBT', 'Patan, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Rukum Chaurjahari Airport', 'RUK', 'VNCJ', 'Chaurjahari, Karnali Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Darchula Airport', 'DAP', 'VNDL', 'Gokuleshwor, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Dhorpatan Airport', '', 'VNDR', 'Dhorpatan, Gandaki Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Doti Airport', 'SIH', 'VNDT', 'Dipayal Silgadhi, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Gorkha Palungtar Airport', 'GKH', 'VNGK', 'Palungtar, Gandaki Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Jiri Airport', 'JIR', 'VNJI', 'Jiri, Bagmati Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Kangeldanda Airport', '', 'VNKL', 'Kangeldanda, Koshi Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Langtang Airport', 'LTG', 'VNLT', 'Langtang, Bagmati Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Lamidanda Airport', 'LDN', 'VNLD', 'Lamidanda, Koshi Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Mahendranagar Airport', 'XMG', 'VNMN', 'Mahendranagar, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Manang Airport', 'NGX', 'VNMA', 'Ngawal, Gandaki Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Masinechaur (Dolpa) Airport', '', 'VNMC', 'Pahada, Karnali Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Meghauli Airport', 'MEY', 'VNMG', 'Meghauli, Bagmati Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Rolpa Airport', 'RPA', 'VNRP', 'Rolpa, Lumbini Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Syangboche Airport', 'SYH', 'VNSB', 'Syangboche, Koshi Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Kalikot Airport', '', '', 'Naraharinath, Karnali Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Bajhang Airport', 'BJH', 'VNBG', 'Jaya Prithvi, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Tikapur Airport', 'TPU', 'VNTP', 'Tikapur, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Kamal Bazar Airport', '', '', 'Kamal Bazar, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Sanfebagar Airport', 'FEB', 'VNSR', 'Sanfebagar, Sudurpashchim Province', None, None, 'Not currently in operation according to CAAN.'),
    ('Khiji Chandeshwori Airport', '', 'VNKC', 'Khiji Chandeshwori, Koshi Province', None, None, 'Not currently in operation according to CAAN.'),
]


def add_remaining_airports(apps, schema_editor):
    Airport = apps.get_model('aviation', 'Airport')
    airports = Airport.objects.using(schema_editor.connection.alias)
    for name, iata, icao, location, latitude, longitude, description in ADDITIONAL_AIRPORTS:
        defaults = {
            'iata_code': iata,
            'icao_code': icao,
            'location': location,
            'description': description,
            'country': 'Nepal',
            'latitude': latitude,
            'longitude': longitude,
        }
        airports.get_or_create(name=name, defaults=defaults)


class Migration(migrations.Migration):

    dependencies = [
        ('aviation', '0011_add_nepal_airports'),
    ]

    operations = [
        migrations.RunPython(add_remaining_airports, migrations.RunPython.noop),
    ]
