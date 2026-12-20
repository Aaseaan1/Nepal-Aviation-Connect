from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from .models import Airport, AirportWeather, AviationNotice, Flight, PassengerMessage


class PublicPagesTests(TestCase):
    def test_home_and_directory_pages_load(self):
        for page in ('home', 'airports', 'flights', 'notices', 'weather', 'airport_map', 'search', 'support'):
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 200)

    def test_day_night_theme_toggle_is_in_navbar(self):
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'data-theme-toggle')
        self.assertContains(response, 'Switch to night theme')
        self.assertContains(response, 'aviation/theme.js')
        self.assertContains(response, 'theme-icon-moon')
        self.assertContains(response, 'theme-icon-sun')

    def test_site_footer_shows_copyright_notice(self):
        response = self.client.get(reverse('home'))

        self.assertContains(response, '© 2027 Nepal Aviation Connect. All rights reserved.')

    def test_passenger_message_is_saved(self):
        response = self.client.post(reverse('support'), {
            'subject': 'Flight schedule question',
            'name': 'Test Passenger',
            'email': 'passenger@example.com',
            'category': PassengerMessage.Category.ENQUIRY,
            'rating': '4',
            'message': 'How can I find airport details?',
        })
        self.assertRedirects(response, reverse('support'))
        self.assertEqual(PassengerMessage.objects.count(), 1)
        saved_message = PassengerMessage.objects.get()
        self.assertEqual(saved_message.subject, 'Flight schedule question')
        self.assertEqual(saved_message.rating, 4)
        self.assertIsNone(saved_message.user_id)
        self.assertEqual(saved_message.response, '')
        self.assertEqual(saved_message.status, PassengerMessage.Status.PENDING)
        self.assertIsNone(saved_message.responded_by_id)
        self.assertIsNone(saved_message.responded_at)

    def test_signed_in_user_is_linked_to_submitted_message(self):
        user = get_user_model().objects.create_user(
            username='traveller',
            password='test-password-123',
        )
        self.client.force_login(user)

        response = self.client.post(reverse('support'), {
            'subject': 'Feedback on airport help',
            'name': 'Test Passenger',
            'email': 'passenger@example.com',
            'category': PassengerMessage.Category.FEEDBACK,
            'rating': '5',
            'message': 'Help desk staff were very helpful.',
        })

        self.assertRedirects(response, reverse('support'))
        saved_message = PassengerMessage.objects.get()
        self.assertEqual(saved_message.user, user)
        self.assertEqual(saved_message.rating, 5)
        self.assertIsNotNone(saved_message.pk)

    def test_invalid_passenger_message_is_not_saved(self):
        response = self.client.post(reverse('support'), {
            'subject': 'A question',
            'name': 'Test Passenger',
            'email': 'not-an-email',
            'category': PassengerMessage.Category.ENQUIRY,
            'message': 'A question',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(PassengerMessage.objects.count(), 0)

    def test_support_page_shows_message_form_without_resource_section(self):
        response = self.client.get(reverse('support'))

        self.assertContains(response, 'Passenger Support')
        self.assertContains(response, 'name="subject"')
        self.assertContains(response, 'name="name"')
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="category"')
        self.assertContains(response, 'name="rating"')
        self.assertContains(response, 'name="message"')
        self.assertContains(
            response,
            '<button class="button button-navy" type="submit">Submit Enquiry</button>',
            html=True,
        )
        self.assertNotContains(response, 'HOW CAN WE HELP?')
        self.assertNotContains(response, 'Find the information you need')
        self.assertNotContains(response, 'Airport directory')
        self.assertNotContains(response, 'Flight records')
        self.assertNotContains(response, 'Aviation notices')
        self.assertNotContains(response, 'not synchronized with live services')
        self.assertNotContains(response, "WE'RE HERE TO HELP")
        self.assertNotContains(response, 'Tell us how we can help')
        self.assertNotContains(response, 'Your message will be stored securely')
        self.assertNotContains(response, 'Do not include sensitive personal')

    def test_home_and_site_search_buttons_use_navy_style(self):
        navy_search_button = '<button class="button button-navy" type="submit">Search</button>'
        passenger_support_button = '<a class="button button-navy" href="/support/">Get passenger support</a>'
        home_response = self.client.get(reverse('home'))

        self.assertContains(home_response, navy_search_button, html=True)
        self.assertContains(home_response, passenger_support_button, html=True)
        self.assertContains(self.client.get(reverse('search')), navy_search_button, html=True)

    def test_home_hides_notice_preview_but_notices_page_keeps_published_notices(self):
        notice = AviationNotice.objects.create(
            title='Power Bank Travel Reminder',
            description="Check your carrier's current rules before traveling.",
            is_published=True,
        )

        home_response = self.client.get(reverse('home'))
        notices_response = self.client.get(reverse('notices'))

        self.assertNotContains(home_response, 'LATEST UPDATES')
        self.assertNotContains(home_response, 'From the noticeboard')
        self.assertNotContains(home_response, notice.title)
        self.assertContains(notices_response, notice.title)

    def test_notice_dates_show_today_even_for_older_notices(self):
        notice = AviationNotice.objects.create(
            title='Older notice',
            description='A passenger reminder.',
            is_published=True,
        )
        old_date = timezone.now() - timedelta(days=1)
        AviationNotice.objects.filter(pk=notice.pk).update(published_at=old_date)

        response = self.client.get(reverse('notices'))
        today_label = date_format(timezone.localdate(), 'M j, Y')
        old_date_label = date_format(timezone.localdate() - timedelta(days=1), 'M j, Y')

        self.assertContains(response, f'<p class="eyebrow">{today_label}</p>', html=True)
        self.assertNotContains(response, old_date_label)

    def test_expired_notices_are_hidden_from_public_pages(self):
        AviationNotice.objects.create(
            title='Expired weather notice',
            description='This notice has expired.',
            notice_type=AviationNotice.NoticeType.WEATHER,
            airport=Airport.objects.get(iata_code='KTM'),
            expires_at=timezone.now() - timedelta(hours=1),
            is_published=True,
        )
        current_notice = AviationNotice.objects.create(
            title='Current weather notice',
            description='This notice is still current.',
            notice_type=AviationNotice.NoticeType.WEATHER,
            airport=Airport.objects.get(iata_code='KTM'),
            expires_at=timezone.now() + timedelta(days=1),
            is_published=True,
        )

        response = self.client.get(reverse('notices'))
        self.assertNotContains(response, 'Expired weather notice')
        self.assertContains(response, 'Current weather notice')
        self.assertContains(response, 'Weather')
        self.assertContains(response, 'Tribhuvan International Airport (KTM)')
        self.assertEqual(current_notice.get_notice_type_display(), 'Weather')

        search_response = self.client.get(reverse('search'), {'q': 'weather notice'})
        self.assertNotContains(search_response, 'Expired weather notice')
        self.assertContains(search_response, 'Current weather notice')

    def test_airport_directory_lists_selected_nepal_airports_only(self):
        response = self.client.get(reverse('airports'))

        self.assertEqual(Airport.objects.filter(country='Nepal').count(), 55)
        self.assertEqual(response.context['airports'].count(), 17)
        airport_codes = list(response.context['airports'].values_list('iata_code', flat=True))
        self.assertEqual(
            airport_codes,
            ['KTM', 'PHH', 'BWA', 'BIR', 'BDP', 'TMI', 'LUA', 'RHP', 'RJB',
             'JKR', 'SIF', 'BHR', 'JMO', 'KEP', 'SKH', 'DHI', 'XMG'],
        )
        pokhara = Airport.objects.get(iata_code='PHH')
        self.assertEqual(pokhara.icao_code, 'VNPR')
        self.assertEqual(Airport.objects.get(iata_code='BIR').icao_code, 'VNVT')
        self.assertEqual(Airport.objects.get(iata_code='KEP').icao_code, 'VNNG')
        self.assertContains(response, '<div class="airport-code">KTM</div>', html=True)
        self.assertContains(response, '<div class="airport-code">PHH</div>', html=True)
        self.assertContains(response, '<div class="airport-code">BWA</div>', html=True)
        self.assertContains(response, 'class="airport-code"', count=17)
        self.assertContains(response, '<details class="listing-card airport-directory-card">', count=17)
        self.assertContains(response, '<span class="airport-details-hint">View full details</span>', count=17)
        self.assertContains(response, '<span class="airport-details-close-hint">Hide details</span>', count=17)
        self.assertNotContains(response, 'airport-logo')
        self.assertContains(response, 'Tribhuvan International Airport')
        self.assertContains(response, 'Pokhara International Airport')
        self.assertContains(response, 'Gautam Buddha International Airport')
        self.assertContains(response, 'Bhadrapur Airport')
        self.assertContains(response, 'Bharatpur Airport')
        self.assertContains(response, 'Biratnagar Airport')
        self.assertContains(response, 'Dhangadhi Airport')
        self.assertContains(response, 'Janakpur Airport')
        self.assertContains(response, 'Nepalgunj Airport')
        self.assertContains(response, 'airport-directory-grid')
        self.assertContains(response, "Browse Nepal's airports by name and code.")
        self.assertContains(response, 'mailto:tia_cao@caanepal.gov.np')
        self.assertNotContains(response, 'Facilities')
        self.assertNotContains(response, 'Coordinates')


    def test_airport_directory_shows_province_contact_and_services(self):
        airport = Airport.objects.get(iata_code='KTM')

        self.assertEqual(airport.province, 'Bagmati')
        self.assertIn('Free Wi-Fi', airport.services)
        self.assertTrue(airport.phone)
        self.assertTrue(airport.email)
        self.assertTrue(airport.description)
        self.assertIsNotNone(airport.pk)

        response = self.client.get(reverse('airports'))
        self.assertContains(response, '<dt>Province</dt><dd>Bagmati</dd>', html=True)
        self.assertContains(response, 'Contact Number')
        self.assertContains(response, 'Free Wi-Fi')

        search_response = self.client.get(reverse('search'), {'q': 'Bagmati'})
        self.assertContains(search_response, 'Tribhuvan International Airport')

    def test_stored_airport_weather_is_shown_on_weather_page(self):
        airport = Airport.objects.get(iata_code='KTM')
        record = AirportWeather.objects.create(
            airport=airport,
            temperature='24.50',
            weather_condition='Partly cloudy',
            wind_speed='12.00',
            visibility='10.00',
            humidity='55.00',
            recorded_at=timezone.now(),
        )

        response = self.client.get(reverse('weather'))

        self.assertContains(response, 'Partly cloudy')
        self.assertContains(response, '24.50 °C')
        self.assertContains(response, '12.00 km/h')
        self.assertContains(response, '10.00 km')
        self.assertContains(response, '55.00%')
        self.assertContains(response, f'Weather #{record.id}')
        self.assertEqual(record.airport_id, airport.id)

    def test_weather_and_map_pages_include_airport_coordinates(self):
        weather_response = self.client.get(reverse('weather'))
        map_response = self.client.get(reverse('airport_map'))

        self.assertContains(weather_response, 'Open-Meteo')
        self.assertContains(weather_response, 'Tribhuvan International Airport')
        self.assertContains(weather_response, 'api.open-meteo.com')
        self.assertContains(map_response, 'OpenStreetMap')
        self.assertContains(map_response, 'Gautam Buddha International Airport')
        self.assertContains(map_response, '27.505560')

    def test_flights_page_shows_departed_flight_details(self):
        now = timezone.now()
        destination = Airport.objects.create(
            name='Manang Airport',
            iata_code='NGX',
            icao_code='VNMA',
            location='Manang, Nepal',
            country='Nepal',
        )
        flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA301',
            aircraft_type='ATR 72',
            origin=Airport.objects.get(iata_code='KTM'),
            destination=destination,
            scheduled_at=now - timedelta(minutes=5),
            scheduled_arrival_at=now + timedelta(hours=2),
            status=Flight.Status.IN_FLIGHT,
        )

        response = self.client.get(reverse('flights'))

        self.assertContains(response, flight.flight_number)
        self.assertContains(response, 'ATR 72')
        self.assertEqual(flight.flight_date, timezone.localdate(flight.scheduled_at))
        self.assertContains(response, flight.origin.name)
        self.assertContains(response, flight.destination.name)
        self.assertContains(response, flight.get_status_display())
        self.assertContains(response, '<details class="flight-group-details" open>')
        self.assertContains(response, 'class="flight-row" role="row"')
        self.assertContains(response, 'role="columnheader">Airline</span>')
        self.assertContains(response, 'role="columnheader">Flight No</span>')
        self.assertContains(response, 'role="columnheader">Route</span>')
        self.assertContains(response, 'role="columnheader">Departs</span>')
        self.assertContains(response, 'role="columnheader">Arrivals</span>')
        self.assertContains(response, 'role="columnheader">Aircraft</span>')
        self.assertContains(response, 'role="columnheader">Status</span>')
        self.assertContains(
            response,
            f'<span class="flight-status-label flight-status-label--departed" data-status-label>{flight.estimated_status_display}</span>',
            html=True,
        )
        self.assertContains(
            response,
            date_format(timezone.localtime(flight.scheduled_at), 'M j, Y · g:i A'),
        )
        self.assertContains(
            response,
            date_format(timezone.localtime(flight.scheduled_arrival_at), 'M j, Y · g:i A'),
        )
        self.assertContains(response, 'Civil Aviation Authority of Nepal (CAAN)')
        self.assertContains(response, 'https://tiairport.com.np/flight-information')
        self.assertContains(response, 'https://www.flightradar24.com/data/airports/ktm')
        self.assertContains(response, 'https://www.flightaware.com/live/airport/VNKT')
        self.assertContains(response, 'Status estimates use scheduled times')
        self.assertContains(response, 'flight-status.js')

        airport_directory = self.client.get(reverse('airports'))
        self.assertNotContains(airport_directory, destination.name)

    def test_populate_flights_command_fills_aircraft_type(self):
        call_command('populate_flights', days=1)

        self.assertGreater(Flight.objects.count(), 0)
        self.assertFalse(Flight.objects.filter(aircraft_type='').exists())
        self.assertIn(
            'ATR 72-500',
            Flight.objects.filter(airline='Buddha Air').values_list('aircraft_type', flat=True).distinct(),
        )
        if Flight.objects.filter(airline='Shree Airlines').exists():
            shree_types = set(
                Flight.objects.filter(airline='Shree Airlines').values_list('aircraft_type', flat=True).distinct()
            )
            self.assertIn('Bombardier CRJ-200', shree_types)
            self.assertIn('Bombardier Dash 8 Q400', shree_types)
            self.assertEqual(
                Flight.aircraft_type_for(
                    'Shree Airlines',
                    Airport.objects.get(iata_code='KTM'),
                    Airport.objects.get(iata_code='PHH'),
                ),
                'Bombardier Dash 8 Q400',
            )
            self.assertEqual(
                Flight.aircraft_type_for(
                    'Shree Airlines',
                    Airport.objects.get(iata_code='KTM'),
                    Airport.objects.get(iata_code='BWA'),
                ),
                'Bombardier CRJ-200',
            )

        response = self.client.get(reverse('flights'))
        self.assertContains(response, 'ATR 72-500')

    def test_estimated_flight_status_follows_departure_and_arrival_times(self):
        now = timezone.now()
        flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA301',
            origin=Airport.objects.get(iata_code='KTM'),
            destination=Airport.objects.get(iata_code='PKR'),
            scheduled_at=now + timedelta(minutes=10),
            scheduled_arrival_at=now + timedelta(minutes=40),
        )

        with patch('aviation.models.timezone.now', return_value=now):
            self.assertEqual(flight.estimated_status, Flight.Status.SCHEDULED)
        with patch('aviation.models.timezone.now', return_value=now + timedelta(minutes=20)):
            self.assertEqual(flight.estimated_status, Flight.Status.IN_FLIGHT)
        with patch('aviation.models.timezone.now', return_value=now + timedelta(minutes=50)):
            self.assertEqual(flight.estimated_status, Flight.Status.LANDED)

    def test_flight_statuses_use_expected_badge_classes(self):
        now = timezone.now()
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PKR')
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA401',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=now + timedelta(hours=1),
            scheduled_arrival_at=now + timedelta(hours=2),
        )
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA403',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=now - timedelta(minutes=5),
            scheduled_arrival_at=now + timedelta(minutes=5),
        )
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA404',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=now,
            status=Flight.Status.DELAYED,
        )
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA405',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=now,
            status=Flight.Status.CANCELLED,
        )
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA402',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=now - timedelta(hours=2),
            scheduled_arrival_at=now - timedelta(hours=1),
        )

        response = self.client.get(reverse('flights'))

        self.assertContains(
            response,
            '<span class="flight-status-label flight-status-label--scheduled" data-status-label>Scheduled</span>',
            html=True,
        )
        self.assertContains(
            response,
            '<span class="flight-status-label flight-status-label--departed" data-status-label>Departed</span>',
            html=True,
        )
        self.assertContains(
            response,
            '<span class="flight-status-label flight-status-label--delayed" data-status-label>Delayed</span>',
            html=True,
        )
        self.assertContains(
            response,
            '<span class="flight-status-label flight-status-label--cancelled" data-status-label>Cancelled</span>',
            html=True,
        )
        self.assertContains(
            response,
            '<span class="flight-status-label flight-status-label--landed" data-status-label>Landed</span>',
            html=True,
        )

    def test_estimated_flight_status_needs_arrival_time_and_preserves_manual_exceptions(self):
        now = timezone.now()
        flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='RA302',
            origin=Airport.objects.get(iata_code='KTM'),
            destination=Airport.objects.get(iata_code='PKR'),
            scheduled_at=now - timedelta(minutes=30),
        )

        with patch('aviation.models.timezone.now', return_value=now):
            self.assertEqual(flight.estimated_status, Flight.Status.IN_FLIGHT)

        for status in (Flight.Status.DELAYED, Flight.Status.CANCELLED):
            with self.subTest(status=status):
                flight.status = status
                self.assertEqual(flight.estimated_status, status)

    def test_flight_page_shows_only_domestic_empty_state(self):
        response = self.client.get(reverse('flights'))

        self.assertContains(response, '<details class="flight-group-details" open>', count=5)
        for period in ('Morning Flights', 'Afternoon Flights', 'Evening Flights', 'Night Flights', 'Midnight Flights'):
            with self.subTest(period=period):
                self.assertContains(response, period)
        self.assertContains(response, 'No flights recorded for this period')
        self.assertNotContains(response, 'International Flight Records')
        self.assertNotContains(response, 'No international flight records yet')

    def test_domestic_flights_are_grouped_by_nepal_local_departure_time(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        base_departure = timezone.localtime(timezone.now()).replace(
            second=0,
            microsecond=0,
        )
        cases = (
            (0, 0, 'Midnight Flights'),
            (4, 59, 'Midnight Flights'),
            (5, 0, 'Morning Flights'),
            (11, 59, 'Morning Flights'),
            (12, 0, 'Afternoon Flights'),
            (16, 59, 'Afternoon Flights'),
            (17, 0, 'Evening Flights'),
            (20, 59, 'Evening Flights'),
            (21, 0, 'Night Flights'),
            (23, 59, 'Night Flights'),
        )
        expected_flights = {period: [] for period in (
            'Morning Flights',
            'Afternoon Flights',
            'Evening Flights',
            'Night Flights',
            'Midnight Flights',
        )}
        for index, (hour, minute, period) in enumerate(cases):
            flight = Flight.objects.create(
                airline='Nepal Airlines',
                flight_number=f'RA{400 + index}',
                origin=kathmandu,
                destination=pokhara,
                scheduled_at=base_departure.replace(hour=hour, minute=minute),
            )
            expected_flights[period].append(flight.flight_number)

        response = self.client.get(reverse('flights'))

        periods = response.context['flight_periods']
        self.assertEqual(
            [period['title'] for period in periods],
            list(expected_flights),
        )
        self.assertEqual(
            {
                period['title']: [flight.flight_number for flight in period['records']]
                for period in periods
            },
            expected_flights,
        )

    def test_flights_page_shows_only_current_date_flights(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        today_at = timezone.localtime(timezone.now()).replace(second=0, microsecond=0)

        def at(day_offset, hour, minute=0):
            return (today_at + timedelta(days=day_offset)).replace(hour=hour, minute=minute)

        today_flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='TZ001',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(0, 0, 30),
            scheduled_arrival_at=at(0, 1, 30),
        )
        yesterday_flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='TZ002',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(-1, 10),
            scheduled_arrival_at=at(-1, 11),
        )
        tomorrow_flight = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='TZ003',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(1, 10),
            scheduled_arrival_at=at(1, 11),
        )
        arriving_today = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='TZ004',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(-1, 23, 30),
            scheduled_arrival_at=at(0, 0, 45),
        )
        departing_today = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='TZ005',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(0, 23, 30),
            scheduled_arrival_at=at(1, 0, 45),
        )

        response = self.client.get(reverse('flights'))

        self.assertEqual(
            list(response.context['domestic_flights'].values_list('pk', flat=True)),
            [arriving_today.pk, today_flight.pk, departing_today.pk],
        )
        self.assertContains(response, today_flight.flight_number)
        self.assertContains(response, arriving_today.flight_number)
        self.assertContains(response, departing_today.flight_number)
        self.assertNotContains(response, yesterday_flight.flight_number)
        self.assertNotContains(response, tomorrow_flight.flight_number)
        self.assertContains(response, date_format(timezone.localdate(), 'l, F j, Y'))

    def test_flights_page_shows_period_records_when_stored_flights_are_not_today(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        today_at = timezone.localtime(timezone.now()).replace(second=0, microsecond=0)

        def at(day_offset, hour, minute=0):
            return (today_at + timedelta(days=day_offset)).replace(hour=hour, minute=minute)

        cases = (
            ('ST001', 1, 'Midnight Flights'),
            ('ST002', 6, 'Morning Flights'),
            ('ST003', 13, 'Afternoon Flights'),
            ('ST004', 18, 'Evening Flights'),
            ('ST005', 22, 'Night Flights'),
        )
        for flight_number, hour, _period_title in cases:
            Flight.objects.create(
                airline='Nepal Airlines',
                flight_number=flight_number,
                origin=kathmandu,
                destination=pokhara,
                scheduled_at=at(-1, hour),
                scheduled_arrival_at=at(-1, hour) + timedelta(hours=1),
            )
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='ST006',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=at(-1, 23, 30),
            scheduled_arrival_at=at(0, 0, 30),
        )

        response = self.client.get(reverse('flights'))

        self.assertNotContains(response, 'No flights recorded for this period')
        for flight_number, _hour, period_title in cases:
            with self.subTest(flight_number=flight_number):
                self.assertContains(response, period_title)
                self.assertContains(response, flight_number)
        self.assertContains(response, 'ST006')
        self.assertEqual(
            {
                period['title']: [flight.flight_number for flight in period['records']]
                for period in response.context['flight_periods']
            },
            {
                'Morning Flights': ['ST002'],
                'Afternoon Flights': ['ST003'],
                'Evening Flights': ['ST004'],
                'Night Flights': ['ST005', 'ST006'],
                'Midnight Flights': ['ST001'],
            },
        )
        self.assertContains(response, date_format(at(0, 6), 'M j, Y · g:i A'))
        self.assertNotContains(response, date_format(at(-1, 6), 'M j, Y · g:i A'))

    def test_flight_page_shows_each_airline_logo_in_the_icon(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        airline_logos = (
            ('Buddha Air', 'U4137', 'buddha-air.png'),
            ('Yeti Airlines', 'YT875', 'yeti-airlines.png'),
            ('Shree Airlines', 'N9825', 'shree-airlines.png'),
        )
        for index, (airline, flight_number, logo) in enumerate(airline_logos):
            Flight.objects.create(
                airline=airline,
                flight_number=flight_number,
                origin=kathmandu,
                destination=pokhara,
                scheduled_at=timezone.now() + timedelta(minutes=index),
            )

        response = self.client.get(reverse('flights'))

        for airline, flight_number, logo in airline_logos:
            with self.subTest(airline=airline):
                self.assertNotContains(response, 'class="flight-airline-name"')
                self.assertContains(response, 'Not listed')
                self.assertContains(response, flight_number)
                self.assertContains(
                    response,
                    (
                        f'<div class="airport-code flight-airline-icon" role="img" aria-label="{airline}">'
                        f'<img class="flight-airline-logo" src="/static/aviation/airlines/{logo}" '
                        'alt="" aria-hidden="true">'
                        '</div>'
                    ),
                    html=True,
                )
                self.assertContains(
                    response,
                    f'<span class="flight-number">{flight_number}</span>',
                    html=True,
                )

    def test_flight_page_separates_domestic_and_international_records(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        doha = Airport.objects.get(iata_code='DOH')
        dubai = Airport.objects.create(
            name='Dubai International Airport',
            iata_code='DXB',
            location='Dubai, United Arab Emirates',
            country='United Arab Emirates',
        )
        domestic = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='NA101',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=timezone.now(),
        )
        international = Flight.objects.create(
            airline='Qatar Airways',
            flight_number='QR101',
            origin=kathmandu,
            destination=doha,
            scheduled_at=timezone.now(),
        )
        foreign_route = Flight.objects.create(
            airline='Qatar Airways',
            flight_number='QR202',
            origin=doha,
            destination=dubai,
            scheduled_at=timezone.now(),
        )

        response = self.client.get(reverse('flights'))

        self.assertEqual(
            list(response.context['domestic_flights'].values_list('pk', flat=True)),
            [domestic.pk],
        )
        self.assertEqual(
            list(response.context['international_flights'].values_list('pk', flat=True)),
            [international.pk],
        )
        domestic_period = next(
            period for period in response.context['flight_periods']
            if domestic in period['records']
        )
        self.assertContains(response, domestic_period['title'])
        self.assertNotContains(response, 'International Flight Records')
        self.assertContains(response, domestic.flight_number)
        self.assertNotContains(response, international.flight_number)
        self.assertNotContains(response, foreign_route.flight_number)


class AdminPortalTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.staff = user_model.objects.create_user(
            username='staff',
            password='test-password-123',
            is_staff=True,
        )
        self.regular_user = user_model.objects.create_user(
            username='traveller',
            password='test-password-123',
        )

    def test_user_model_stores_full_name_role_and_account_fields(self):
        user_model = get_user_model()
        passenger = user_model.objects.create_user(
            username='passenger1',
            password='TestPass123!xyz',
            full_name='Test Passenger',
            email='passenger1@example.com',
        )
        self.assertIsNotNone(passenger.pk)
        self.assertEqual(passenger.full_name, 'Test Passenger')
        self.assertEqual(passenger.get_full_name(), 'Test Passenger')
        self.assertEqual(passenger.email, 'passenger1@example.com')
        self.assertTrue(passenger.check_password('TestPass123!xyz'))
        self.assertNotEqual(passenger.password, 'TestPass123!xyz')
        self.assertEqual(passenger.role, user_model.Role.PASSENGER)
        self.assertIsNotNone(passenger.date_joined)
        self.assertTrue(passenger.is_active)

        self.assertEqual(self.staff.role, user_model.Role.STAFF)
        superuser = user_model.objects.create_superuser(
            username='boss',
            password='TestPass123!xyz',
            full_name='Boss Admin',
        )
        self.assertEqual(superuser.role, user_model.Role.ADMIN)
        self.assertEqual(superuser.get_full_name(), 'Boss Admin')

    def test_registration_forms_collect_full_name_email_and_role(self):
        customer_response = self.client.post(reverse('customer_register'), {
            'full_name': 'Customer One',
            'username': 'customer1',
            'email': 'customer1@example.com',
            'password1': 'TestPass123!xyz',
            'password2': 'TestPass123!xyz',
        })
        self.assertRedirects(customer_response, reverse('customer_login'))
        customer = get_user_model().objects.get(username='customer1')
        self.assertEqual(customer.full_name, 'Customer One')
        self.assertEqual(customer.email, 'customer1@example.com')
        self.assertEqual(customer.role, get_user_model().Role.PASSENGER)

        staff_response = self.client.post(reverse('portal_register'), {
            'full_name': 'Staff One',
            'username': 'staff1',
            'email': 'staff1@example.com',
            'password1': 'TestPass123!xyz',
            'password2': 'TestPass123!xyz',
        })
        self.assertRedirects(staff_response, reverse('portal_login'))
        staff_user = get_user_model().objects.get(username='staff1')
        self.assertTrue(staff_user.is_staff)
        self.assertEqual(staff_user.role, get_user_model().Role.STAFF)
        self.assertEqual(staff_user.get_full_name(), 'Staff One')

    def test_admin_portal_has_day_night_theme_toggle(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('portal_dashboard'))

        self.assertContains(response, 'data-theme-toggle')
        self.assertContains(response, 'aviation/theme.js')

    def test_dashboard_redirects_to_custom_login(self):
        response = self.client.get(reverse('portal_dashboard'))

        self.assertRedirects(response, f'{reverse("portal_login")}?next={reverse("portal_dashboard")}')

    def test_staff_login_uses_the_portal_submit_button(self):
        response = self.client.get(reverse('portal_login'))

        self.assertContains(
            response,
            '<button class="portal-button" type="submit">Sign in <span aria-hidden="true">→</span></button>',
            html=True,
        )

    def test_staff_can_sign_in_to_custom_dashboard(self):
        response = self.client.post(reverse('portal_login'), {
            'username': 'staff',
            'password': 'test-password-123',
        })

        self.assertRedirects(response, reverse('portal_dashboard'))
        dashboard = self.client.get(reverse('portal_dashboard'))
        self.assertContains(dashboard, 'WORKSPACE OVERVIEW')
        self.assertContains(dashboard, 'Passenger Message')
        self.assertContains(dashboard, 'INBOX')
        self.assertContains(dashboard, 'passenger-message-table')
        self.assertContains(dashboard, 'No passenger messages yet.')
        self.assertContains(dashboard, f'href="{reverse("portal_airports")}"')
        self.assertContains(dashboard, f'href="{reverse("portal_flights")}"')
        self.assertContains(dashboard, f'href="{reverse("portal_notices")}"')
        self.assertContains(dashboard, f'href="{reverse("portal_messages")}"')

    def test_dashboard_counts_only_nepal_airports(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse('portal_dashboard'))

        self.assertEqual(Airport.objects.count(), 56)
        self.assertEqual(response.context['airport_count'], 55)
        self.assertContains(response, '<strong>55</strong>', html=True)

    def test_dashboard_displays_passenger_messages_in_a_table(self):
        PassengerMessage.objects.create(
            subject='Airport contact information',
            name='Table Passenger',
            email='table.passenger@example.com',
            category=PassengerMessage.Category.ENQUIRY,
            message='Please share the airport contact information.',
        )
        self.client.force_login(self.staff)

        response = self.client.get(reverse('portal_dashboard'))

        self.assertContains(response, 'passenger-message-table')
        self.assertContains(response, '<th scope="col">Subject</th>', html=True)
        self.assertContains(response, '<th scope="col">Category</th>', html=True)
        self.assertContains(response, 'Airport contact information')
        self.assertContains(response, 'Table Passenger')
        self.assertContains(response, 'table.passenger@example.com')
        self.assertContains(response, 'Please share the airport contact information.')

    def test_submitted_subject_appears_in_staff_message_inbox(self):
        response = self.client.post(reverse('support'), {
            'subject': 'Delayed flight question',
            'name': 'Inbox Passenger',
            'email': 'inbox.passenger@example.com',
            'category': PassengerMessage.Category.ENQUIRY,
            'message': 'Where can I check the latest update?',
        })
        self.assertRedirects(response, reverse('support'))

        self.client.force_login(self.staff)
        inbox = self.client.get(reverse('portal_messages'))

        self.assertContains(inbox, '<th scope="col">Subject</th>', html=True)
        self.assertContains(inbox, 'Delayed flight question')
        self.assertContains(inbox, 'Inbox Passenger')
        self.assertContains(inbox, 'inbox.passenger@example.com')
        self.assertContains(inbox, 'Where can I check the latest update?')

    def test_staff_message_inbox_supports_search_and_pagination(self):
        PassengerMessage.objects.create(
            subject='Lost baggage question',
            name='Search Match',
            email='match@example.com',
            category=PassengerMessage.Category.ENQUIRY,
            message='A lost bag enquiry.',
        )
        PassengerMessage.objects.create(
            subject='General feedback',
            name='Other Message',
            email='other@example.com',
            category=PassengerMessage.Category.FEEDBACK,
            message='General feedback.',
        )
        self.client.force_login(self.staff)

        response = self.client.get(reverse('portal_messages'), {'q': 'lost baggage'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<th scope="col">Subject</th>', html=True)
        self.assertContains(response, 'Lost baggage question')
        self.assertContains(response, 'Search Match')
        self.assertNotContains(response, 'Other Message')
        self.assertEqual(response.context['page_obj'].paginator.count, 1)

        PassengerMessage.objects.bulk_create([
            PassengerMessage(
                subject=f'Passenger question {index}',
                name=f'Passenger {index}',
                email=f'passenger{index}@example.com',
                category=PassengerMessage.Category.ENQUIRY,
                message=f'Message {index}',
            )
            for index in range(21)
        ])
        first_page = self.client.get(reverse('portal_messages'))
        second_page = self.client.get(reverse('portal_messages'), {'page': 2})

        self.assertEqual(len(first_page.context['page_obj'].object_list), 20)
        self.assertEqual(len(second_page.context['page_obj'].object_list), 3)
        self.assertContains(second_page, 'Page 2 of 2')

    def test_message_inbox_requires_staff_access(self):
        response = self.client.get(reverse('portal_messages'))
        self.assertRedirects(
            response,
            f'{reverse("portal_login")}?next={reverse("portal_messages")}',
        )

        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(reverse('portal_messages')).status_code, 403)

    def test_non_staff_user_cannot_sign_in_or_view_dashboard(self):
        response = self.client.post(reverse('portal_login'), {
            'username': 'traveller',
            'password': 'test-password-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'not authorized')

        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(reverse('portal_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('portal_airports')).status_code, 403)
        self.assertEqual(self.client.get(reverse('portal_notices')).status_code, 403)

    def test_legacy_django_admin_url_redirects_to_custom_portal(self):
        self.client.force_login(self.staff)

        for path in ('/admin/records/', '/admin/records/aviation/airport/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertRedirects(response, reverse('portal_dashboard'))

    def test_staff_can_create_update_and_delete_airport_records(self):
        self.client.force_login(self.staff)
        airport_data = {
            'name': 'Test Regional Airport',
            'iata_code': 'TRA',
            'icao_code': 'VNTR',
            'location': 'Test District',
            'province': 'Gandaki',
            'country': 'Nepal',
            'phone': '01-1234567',
            'email': 'test@example.com',
            'description': 'A test airport.',
            'services': 'Terminal',
            'latitude': '27.123456',
            'longitude': '85.123456',
        }

        response = self.client.post(reverse('portal_airport_create'), airport_data)

        self.assertRedirects(response, reverse('portal_airports'))
        airport = Airport.objects.get(iata_code='TRA')
        self.assertEqual(airport.province, 'Gandaki')
        self.assertEqual(airport.phone, '01-1234567')
        self.assertEqual(airport.email, 'test@example.com')
        self.assertEqual(airport.services, 'Terminal')
        airport_list = self.client.get(reverse('portal_airports'), {'q': 'Test Regional Airport'})
        self.assertContains(airport_list, 'Test Regional Airport')
        self.assertContains(
            airport_list,
            '<button class="btn btn-portal-navy" type="submit">Search</button>',
            html=True,
        )
        self.assertContains(
            airport_list,
            f'<a class="btn btn-success" href="{reverse("portal_airport_create")}">Add airport</a>',
            html=True,
        )

        updated_airport_data = {**airport_data, 'name': 'Updated Regional Airport'}
        response = self.client.post(
            reverse('portal_airport_edit', args=[airport.pk]),
            updated_airport_data,
        )
        self.assertRedirects(response, reverse('portal_airports'))
        airport.refresh_from_db()
        self.assertEqual(airport.name, 'Updated Regional Airport')

        delete_url = reverse('portal_airport_delete', args=[airport.pk])
        self.assertContains(self.client.get(delete_url), 'Delete airport')
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('portal_airports'))
        self.assertFalse(Airport.objects.filter(pk=airport.pk).exists())

    def test_airport_used_by_a_flight_cannot_be_deleted(self):
        self.client.force_login(self.staff)
        airport = Airport.objects.get(iata_code='KTM')
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='NA401',
            origin=airport,
            destination=Airport.objects.get(iata_code='PHH'),
            scheduled_at=timezone.now(),
        )

        response = self.client.get(reverse('portal_airport_delete', args=[airport.pk]))
        self.assertContains(response, 'cannot be deleted')
        self.assertNotContains(response, 'Delete airport</button>')

        response = self.client.post(reverse('portal_airport_delete', args=[airport.pk]))
        self.assertRedirects(response, reverse('portal_airports'))
        self.assertTrue(Airport.objects.filter(pk=airport.pk).exists())

    def test_staff_can_respond_to_passenger_message(self):
        passenger_message = PassengerMessage.objects.create(
            subject='Feedback on airport help',
            name='Test Passenger',
            email='passenger@example.com',
            category=PassengerMessage.Category.FEEDBACK,
            rating=5,
            message='Help desk staff were very helpful.',
        )
        self.client.force_login(self.staff)

        respond_url = reverse('portal_message_respond', args=[passenger_message.pk])
        self.assertContains(self.client.get(respond_url), 'Save response')

        self.assertEqual(passenger_message.status, PassengerMessage.Status.PENDING)
        response = self.client.post(respond_url, {
            'response': 'Thank you for the feedback.',
            'status': PassengerMessage.Status.PENDING,
        })
        self.assertRedirects(response, reverse('portal_messages'))
        passenger_message.refresh_from_db()
        self.assertEqual(passenger_message.response, 'Thank you for the feedback.')
        self.assertEqual(passenger_message.status, PassengerMessage.Status.RESPONDED)
        self.assertEqual(passenger_message.responded_by, self.staff)
        self.assertIsNotNone(passenger_message.responded_at)
        self.assertGreaterEqual(passenger_message.responded_at, passenger_message.submitted_at)

        message_list = self.client.get(reverse('portal_messages'))
        self.assertContains(message_list, '5 / 5')
        self.assertContains(message_list, 'Responded')
        self.assertContains(message_list, 'Thank you for the feedback.')
        self.assertContains(message_list, 'staff')
        self.assertContains(message_list, 'Edit response')

        response = self.client.post(respond_url, {
            'response': 'Thank you for the feedback. Closing this query.',
            'status': PassengerMessage.Status.CLOSED,
        })
        self.assertRedirects(response, reverse('portal_messages'))
        passenger_message.refresh_from_db()
        self.assertEqual(passenger_message.status, PassengerMessage.Status.CLOSED)
        self.assertContains(self.client.get(reverse('portal_messages')), 'Closed')

    def test_staff_can_create_update_and_delete_aviation_notices(self):
        self.client.force_login(self.staff)
        notice_data = {
            'airport': 'KTM',
            'title': 'Weather advisory',
            'description': 'Check local conditions before travelling.',
            'notice_type': AviationNotice.NoticeType.WEATHER,
            'expires_at': (timezone.localtime(timezone.now()) + timedelta(days=7)).strftime('%Y-%m-%dT%H:%M'),
            'is_published': 'on',
        }

        response = self.client.post(reverse('portal_notice_create'), notice_data)

        self.assertRedirects(response, reverse('portal_notices'))
        notice = AviationNotice.objects.get(title='Weather advisory')
        self.assertTrue(notice.is_published)
        self.assertEqual(notice.airport.iata_code, 'KTM')
        self.assertEqual(notice.notice_type, AviationNotice.NoticeType.WEATHER)
        self.assertIsNotNone(notice.expires_at)
        self.assertEqual(notice.created_by, self.staff)
        self.assertIsNotNone(notice.pk)
        notice_list = self.client.get(reverse('portal_notices'))
        self.assertContains(notice_list, 'Weather advisory')
        self.assertContains(notice_list, 'Tribhuvan International Airport (KTM)')
        self.assertContains(notice_list, 'staff')
        self.assertContains(
            notice_list,
            f'<a class="btn btn-success" href="{reverse("portal_notice_create")}">Add notice</a>',
            html=True,
        )
        self.assertContains(
            notice_list,
            '<button class="btn btn-portal-navy" type="submit">Search</button>',
            html=True,
        )

        updated_notice_data = {**notice_data, 'title': 'Updated weather advisory', 'is_published': ''}
        response = self.client.post(
            reverse('portal_notice_edit', args=[notice.pk]),
            updated_notice_data,
        )
        self.assertRedirects(response, reverse('portal_notices'))
        notice.refresh_from_db()
        self.assertEqual(notice.title, 'Updated weather advisory')
        self.assertFalse(notice.is_published)

        delete_url = reverse('portal_notice_delete', args=[notice.pk])
        self.assertContains(self.client.get(delete_url), 'Delete notice')
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('portal_notices'))
        self.assertFalse(AviationNotice.objects.filter(pk=notice.pk).exists())

    def test_staff_can_create_update_and_delete_airport_weather(self):
        self.client.force_login(self.staff)
        recorded_at = timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M')
        weather_data = {
            'airport': 'KTM',
            'temperature': '24.50',
            'weather_condition': 'Partly cloudy',
            'wind_speed': '12.00',
            'visibility': '10.00',
            'humidity': '55.00',
            'recorded_at': recorded_at,
        }

        response = self.client.post(reverse('portal_weather_create'), weather_data)
        self.assertRedirects(response, reverse('portal_weather'))
        record = AirportWeather.objects.get(
            airport__iata_code='KTM',
            weather_condition='Partly cloudy',
            temperature='24.50',
        )
        self.assertEqual(record.airport.iata_code, 'KTM')
        self.assertEqual(str(record.temperature), '24.50')
        self.assertEqual(str(record.wind_speed), '12.00')
        self.assertEqual(str(record.visibility), '10.00')
        self.assertEqual(str(record.humidity), '55.00')

        weather_list = self.client.get(reverse('portal_weather'))
        self.assertContains(weather_list, 'Partly cloudy')
        self.assertContains(weather_list, '10.00 km')

        updated_data = {**weather_data, 'weather_condition': 'Clear sky', 'temperature': '26.00'}
        response = self.client.post(
            reverse('portal_weather_edit', args=[record.pk]),
            updated_data,
        )
        self.assertRedirects(response, reverse('portal_weather'))
        record.refresh_from_db()
        self.assertEqual(record.weather_condition, 'Clear sky')
        self.assertEqual(str(record.temperature), '26.00')

        delete_url = reverse('portal_weather_delete', args=[record.pk])
        self.assertContains(self.client.get(delete_url), 'Delete weather record')
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('portal_weather'))
        self.assertFalse(AirportWeather.objects.filter(pk=record.pk).exists())

    def test_staff_can_create_update_and_delete_flight_records(self):
        departure = timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M')
        arrival = (timezone.localtime(timezone.now()) + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M')
        self.client.force_login(self.staff)

        response = self.client.post(reverse('portal_flight_create'), {
            'airline': 'Nepal Airlines',
            'flight_number': 'NA301',
            'aircraft_type': 'Airbus A320',
            'gate': 'A3',
            'origin': 'Tribhuvan International Airport',
            'destination': 'PHH',
            'scheduled_at': departure,
            'scheduled_arrival_at': arrival,
            'status': Flight.Status.SCHEDULED,
        })
        self.assertRedirects(response, reverse('portal_flights'))
        flight = Flight.objects.get(flight_number='NA301')
        self.assertEqual(flight.aircraft_type, 'Airbus A320')
        self.assertEqual(flight.origin_id, Airport.objects.get(iata_code='KTM').id)
        self.assertEqual(flight.destination_id, Airport.objects.get(iata_code='PHH').id)
        self.assertIsNotNone(flight.pk)
        self.assertEqual(flight.flight_date, timezone.localdate(flight.scheduled_at))

        response = self.client.get(reverse('portal_flights'), {'type': 'domestic'})
        self.assertContains(
            response,
            f'<a class="btn btn-success" href="{reverse("portal_flight_create")}">Add flight</a>',
            html=True,
        )
        self.assertContains(
            response,
            '<button class="btn btn-secondary" type="submit">Filter</button>',
            html=True,
        )
        self.assertContains(response, 'table-striped')
        self.assertContains(response, 'table-sm')
        self.assertContains(response, 'flight-record-table')
        self.assertContains(response, 'flight-table-responsive')
        self.assertContains(response, 'data-label="From"')
        self.assertContains(response, 'd-flex flex-nowrap gap-1')
        self.assertContains(response, 'btn btn-sm btn-warning')
        self.assertContains(response, 'btn btn-sm btn-danger')
        expected_depart_time = timezone.localtime(flight.scheduled_at).strftime('%I:%M %p').lstrip('0')
        self.assertContains(
            response,
            f'<span class="flight-mobile-label">Depart Time</span>{expected_depart_time}',
            html=True,
        )
        local_departure = timezone.localtime(flight.scheduled_at)
        previous_date_format = (
            f'{local_departure.strftime("%b")} {local_departure.day}, '
            f'{local_departure.year} · {expected_depart_time}'
        )
        self.assertNotContains(response, previous_date_format)
        for heading in ('Airline', 'Flight No', 'Aircraft Type', 'From', 'To', 'Flight Date', 'Depart Time', 'Arrival Time', 'Status'):
            self.assertContains(response, f'<th scope="col">{heading}</th>', html=True)
        self.assertNotContains(response, '<th scope="col">Gate</th>', html=True)
        self.assertContains(response, 'Airbus A320')
        self.assertContains(response, 'NA301')
        self.assertContains(response, 'airline-icon')

        response = self.client.post(reverse('portal_flight_edit', args=[flight.pk]), {
            'airline': 'Nepal Airlines',
            'flight_number': 'NA302',
            'aircraft_type': 'ATR 72',
            'gate': 'B2',
            'origin': 'KTM',
            'destination': 'Pokhara International Airport',
            'scheduled_at': departure,
            'scheduled_arrival_at': arrival,
            'status': Flight.Status.DELAYED,
        })
        self.assertRedirects(response, reverse('portal_flights'))
        flight.refresh_from_db()
        self.assertEqual(flight.flight_number, 'NA302')
        self.assertEqual(flight.aircraft_type, 'ATR 72')
        self.assertEqual(flight.gate, 'B2')
        self.assertEqual(flight.status, Flight.Status.DELAYED)

        delete_url = reverse('portal_flight_delete', args=[flight.pk])
        self.assertContains(self.client.get(delete_url), 'Delete flight')
        self.assertTrue(Flight.objects.filter(pk=flight.pk).exists())
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('portal_flights'))
        self.assertFalse(Flight.objects.filter(pk=flight.pk).exists())

    def test_qatar_airways_flight_uses_the_supplied_airline_symbol(self):
        Flight.objects.create(
            airline='Qatar Airways',
            flight_number='QR645',
            origin=Airport.objects.get(iata_code='KTM'),
            destination=Airport.objects.get(iata_code='DOH'),
            scheduled_at=timezone.now(),
        )
        self.client.force_login(self.staff)

        response = self.client.get(reverse('portal_flights'))

        self.assertContains(response, 'Qatar Airways')
        self.assertContains(response, 'src="/static/aviation/qatar-airways-symbol.png"')

    def test_flight_form_rejects_airports_not_in_directory(self):
        self.client.force_login(self.staff)
        form_response = self.client.get(reverse('portal_flight_create'))
        self.assertContains(form_response, 'name="origin"')
        self.assertContains(form_response, 'name="destination"')
        self.assertNotContains(form_response, 'Type an airport name or IATA code from the Airport Directory.')
        self.assertNotContains(form_response, '<select name="origin"')
        self.assertNotContains(form_response, '<select name="destination"')

        response = self.client.post(reverse('portal_flight_create'), {
            'airline': 'Nepal Airlines',
            'flight_number': 'NA303',
            'gate': '',
            'origin': 'Unknown Airport',
            'destination': 'PHH',
            'scheduled_at': timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M'),
            'scheduled_arrival_at': '',
            'status': Flight.Status.SCHEDULED,
        })

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'],
            'origin',
            'Enter an airport name, IATA code, or ICAO code from the Airport Directory.',
        )
        self.assertEqual(Flight.objects.count(), 0)

    def test_staff_can_create_flight_using_icao_airport_codes(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse('portal_flight_create'), {
            'airline': 'Qatar Airways',
            'flight_number': 'QR645',
            'gate': '',
            'origin': 'VNKT',
            'destination': 'OTHH',
            'scheduled_at': timezone.localtime(timezone.now()).strftime('%Y-%m-%dT%H:%M'),
            'scheduled_arrival_at': '',
            'status': Flight.Status.SCHEDULED,
        })

        self.assertRedirects(response, reverse('portal_flights'))
        flight = Flight.objects.get(flight_number='QR645')
        self.assertEqual(flight.origin.iata_code, 'KTM')
        self.assertEqual(flight.origin.icao_code, 'VNKT')
        self.assertEqual(flight.destination.iata_code, 'DOH')
        self.assertEqual(flight.destination.icao_code, 'OTHH')

    def test_staff_flight_list_filters_domestic_and_international_records(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        doha = Airport.objects.get(iata_code='DOH')
        domestic = Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='NA401',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=timezone.now(),
        )
        international = Flight.objects.create(
            airline='Qatar Airways',
            flight_number='QR401',
            origin=kathmandu,
            destination=doha,
            scheduled_at=timezone.now(),
        )
        self.client.force_login(self.staff)

        domestic_response = self.client.get(reverse('portal_flights'), {'type': 'domestic'})
        international_response = self.client.get(reverse('portal_flights'), {'type': 'international'})

        self.assertContains(domestic_response, domestic.flight_number)
        self.assertNotContains(domestic_response, international.flight_number)
        self.assertContains(international_response, international.flight_number)
        self.assertNotContains(international_response, domestic.flight_number)

    def test_flight_management_requires_staff_access(self):
        list_url = reverse('portal_flights')
        create_url = reverse('portal_flight_create')
        response = self.client.get(list_url)
        self.assertRedirects(response, f'{reverse("portal_login")}?next={list_url}')
        self.assertRedirects(self.client.get(create_url), f'{reverse("portal_login")}?next={create_url}')

        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(list_url).status_code, 403)
        self.assertEqual(self.client.get(create_url).status_code, 403)

    def test_flight_admin_can_filter_by_domestic_and_international_type(self):
        kathmandu = Airport.objects.get(iata_code='KTM')
        pokhara = Airport.objects.get(iata_code='PHH')
        doha = Airport.objects.get(iata_code='DOH')
        Flight.objects.create(
            airline='Nepal Airlines',
            flight_number='NA101',
            origin=kathmandu,
            destination=pokhara,
            scheduled_at=timezone.now(),
        )
        Flight.objects.create(
            airline='Qatar Airways',
            flight_number='QR101',
            origin=kathmandu,
            destination=doha,
            scheduled_at=timezone.now(),
        )
        superuser = get_user_model().objects.create_superuser(
            username='flight-admin',
            password='test-password-123',
            email='flight-admin@example.com',
        )
        self.client.force_login(superuser)

        domestic_response = self.client.get(reverse('portal_flights'), {'type': 'domestic'})
        international_response = self.client.get(reverse('portal_flights'), {'type': 'international'})

        self.assertContains(domestic_response, 'NA101')
        self.assertNotContains(domestic_response, 'QR101')
        self.assertContains(international_response, 'QR101')
        self.assertNotContains(international_response, 'NA101')
