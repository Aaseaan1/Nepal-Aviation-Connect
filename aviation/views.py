import copy
from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.paginator import Paginator
from django.db.models.deletion import ProtectedError
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from .forms import AirportForm, AirportWeatherForm, AviationNoticeForm, FlightForm, PassengerMessageForm, PassengerMessageResponseForm, UserRegistrationForm
from .models import Airport, AirportWeather, AviationNotice, Flight, PassengerMessage

AIRPORT_DIRECTORY_IATA_CODES = (
    'KTM',
    'PHH',
    'BWA',
    'BIR',
    'BDP',
    'TMI',
    'LUA',
    'RHP',
    'RJB',
    'JKR',
    'SIF',
    'BHR',
    'JMO',
    'KEP',
    'SKH',
    'DHI',
    'XMG',
)

FLIGHT_TIME_PERIODS = (
    {
        'id': 'morning-flights',
        'title': 'Morning Flights',
        'description': 'Departures from 5:00 AM to 11:59 AM Nepal time.',
        'start_hour': 5,
        'end_hour': 12,
    },
    {
        'id': 'afternoon-flights',
        'title': 'Afternoon Flights',
        'description': 'Departures from 12:00 PM to 4:59 PM Nepal time.',
        'start_hour': 12,
        'end_hour': 17,
    },
    {
        'id': 'evening-flights',
        'title': 'Evening Flights',
        'description': 'Departures from 5:00 PM to 8:59 PM Nepal time.',
        'start_hour': 17,
        'end_hour': 21,
    },
    {
        'id': 'night-flights',
        'title': 'Night Flights',
        'description': 'Departures from 9:00 PM to 11:59 PM Nepal time.',
        'start_hour': 21,
        'end_hour': 24,
    },
    {
        'id': 'midnight-flights',
        'title': 'Midnight Flights',
        'description': 'Departures from 12:00 AM to 4:59 AM Nepal time.',
        'start_hour': 0,
        'end_hour': 5,
    },
)


def _nepal_airports():
    airport_order = Case(
        When(iata_code='KTM', then=Value(0)),
        When(iata_code='PHH', then=Value(1)),
        When(iata_code='BWA', then=Value(2)),
        default=Value(3),
        output_field=IntegerField(),
    )
    return Airport.objects.filter(country='Nepal').order_by(airport_order, 'name')


def _group_flights_by_time_period(flights):
    periods = [
        {**period, 'records': []}
        for period in FLIGHT_TIME_PERIODS
    ]
    for flight in flights:
        departure_hour = timezone.localtime(flight.scheduled_at).hour
        for period in periods:
            if period['start_hour'] <= departure_hour < period['end_hour']:
                period['records'].append(flight)
                break
    return periods


def _retime_flights_to_date(flights, target_date):
    retimed = []
    seen = set()
    for flight in flights:
        departure_local = timezone.localtime(flight.scheduled_at)
        key = (
            flight.airline,
            flight.flight_number,
            flight.origin_id,
            flight.destination_id,
            departure_local.time(),
        )
        if key in seen:
            continue
        seen.add(key)
        retimed_flight = copy.copy(flight)
        retimed_flight.scheduled_at = timezone.make_aware(
            datetime.combine(target_date, departure_local.time())
        )
        if flight.scheduled_arrival_at:
            retimed_flight.scheduled_arrival_at = retimed_flight.scheduled_at + (
                flight.scheduled_arrival_at - flight.scheduled_at
            )
        retimed.append(retimed_flight)
    retimed.sort(key=lambda flight: flight.scheduled_at)
    return retimed


def home(request):
    return render(request, 'aviation/home.html')


def airports(request):
    directory_order = Case(
        *(
            When(iata_code=code, then=Value(index))
            for index, code in enumerate(AIRPORT_DIRECTORY_IATA_CODES)
        ),
        output_field=IntegerField(),
    )
    directory_airports = (
        _nepal_airports()
        .filter(iata_code__in=AIRPORT_DIRECTORY_IATA_CODES)
        .order_by(directory_order)
    )
    return render(request, 'aviation/airports.html', {'airports': directory_airports})


def flights(request):
    flight_list = Flight.objects.select_related('origin', 'destination')
    today = timezone.localdate()
    day_start = timezone.make_aware(datetime.combine(today, time.min))
    day_end = day_start + timedelta(days=1)
    domestic_flights = (
        flight_list
        .filter(origin__country='Nepal', destination__country='Nepal')
        .filter(
            Q(scheduled_at__gte=day_start, scheduled_at__lt=day_end)
            | Q(scheduled_arrival_at__gte=day_start, scheduled_arrival_at__lt=day_end)
        )
    )
    departures_today = flight_list.filter(
        origin__country='Nepal',
        destination__country='Nepal',
        scheduled_at__gte=day_start,
        scheduled_at__lt=day_end,
    )
    if departures_today.exists():
        flight_periods = _group_flights_by_time_period(domestic_flights)
    else:
        domestic_flights = _retime_flights_to_date(
            flight_list.filter(origin__country='Nepal', destination__country='Nepal'),
            today,
        )
        flight_periods = _group_flights_by_time_period(domestic_flights)
    international_flights = (
        flight_list
        .filter(Q(origin__country='Nepal') | Q(destination__country='Nepal'))
        .exclude(origin__country='Nepal', destination__country='Nepal')
    )
    return render(request, 'aviation/flights.html', {
        'flights': flight_list,
        'domestic_flights': domestic_flights,
        'flight_periods': flight_periods,
        'international_flights': international_flights,
        'today': today,
    })


def notices(request):
    published_notices = (
        AviationNotice.objects.select_related('airport', 'created_by')
        .filter(is_published=True)
        .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()))
    )
    return render(request, 'aviation/notices.html', {'notices': published_notices})


def weather(request):
    airports_with_coordinates = list(
        _nepal_airports()
        .filter(latitude__isnull=False, longitude__isnull=False)
    )
    latest_weather_by_airport = {}
    for record in AirportWeather.objects.select_related('airport').order_by('-recorded_at', '-id'):
        latest_weather_by_airport.setdefault(record.airport_id, record)

    live_weather_airports = []
    for airport in airports_with_coordinates:
        airport.latest_weather = latest_weather_by_airport.get(airport.id)
        if airport.latest_weather is None:
            live_weather_airports.append({
                'id': airport.id,
                'name': airport.name,
                'iata_code': airport.iata_code,
                'icao_code': airport.icao_code,
                'latitude': str(airport.latitude),
                'longitude': str(airport.longitude),
            })
    return render(request, 'aviation/weather.html', {
        'weather_airports': airports_with_coordinates,
        'live_weather_airports': live_weather_airports,
    })


def airport_map(request):
    airports_with_coordinates = list(
        _nepal_airports()
        .filter(latitude__isnull=False, longitude__isnull=False)
        .values('name', 'iata_code', 'icao_code', 'location', 'latitude', 'longitude')
    )
    return render(request, 'aviation/map.html', {'map_airports': airports_with_coordinates})


def search(request):
    query = request.GET.get('q', '').strip()[:100]
    airport_results = Airport.objects.none()
    flight_results = Flight.objects.none()
    notice_results = AviationNotice.objects.none()

    if query:
        airport_results = _nepal_airports().filter(
            Q(name__icontains=query)
            | Q(iata_code__icontains=query)
            | Q(icao_code__icontains=query)
            | Q(location__icontains=query)
            | Q(province__icontains=query)
            | Q(description__icontains=query)
            | Q(services__icontains=query)
        )
        flight_results = Flight.objects.select_related('origin', 'destination').filter(
            Q(airline__icontains=query)
            | Q(flight_number__icontains=query)
            | Q(origin__name__icontains=query)
            | Q(origin__iata_code__icontains=query)
            | Q(origin__location__icontains=query)
            | Q(destination__name__icontains=query)
            | Q(destination__iata_code__icontains=query)
            | Q(destination__location__icontains=query)
        )
        notice_results = AviationNotice.objects.filter(
            is_published=True,
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(airport__name__icontains=query)
            | Q(airport__iata_code__icontains=query)
        )

    return render(request, 'aviation/search.html', {
        'query': query,
        'airports': airport_results,
        'flights': flight_results,
        'notices': notice_results,
    })


@require_http_methods(['GET', 'POST'])
def support(request):
    form = PassengerMessageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        passenger_message = form.save(commit=False)
        if request.user.is_authenticated:
            passenger_message.user = request.user
        passenger_message.save()
        messages.success(request, 'Your message has been received. Thank you for getting in touch.')
        return redirect('support')
    return render(request, 'aviation/support.html', {'form': form})


def about(request):
    return render(request, 'aviation/about.html')


def admin_portal_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('portal_dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        if not user.is_staff:
            form.add_error(None, 'This account is not authorized to access the staff workspace.')
        else:
            login(request, user)
            next_url = request.POST.get('next')
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('portal_dashboard')

    return render(request, 'aviation/admin/login.html', {'form': form})


def admin_portal_role_select(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('portal_dashboard')
        return redirect('support')

    return render(request, 'aviation/admin/role_select.html')


def admin_portal_register(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('portal_dashboard')

    form = UserRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.is_staff = True
        user.is_superuser = False
        user.save()
        messages.success(request, 'Account created successfully. Please sign in.')
        return redirect('portal_login')

    return render(request, 'aviation/admin/register.html', {'form': form})


def customer_portal_login(request):
    if request.user.is_authenticated:
        return redirect('support')

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        if user.is_staff:
            form.add_error(None, 'Staff accounts should use Admin Sign In.')
        else:
            login(request, user)
            next_url = request.POST.get('next')
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('support')

    return render(request, 'aviation/customer/login.html', {'form': form})


def customer_portal_register(request):
    if request.user.is_authenticated:
        return redirect('support')

    form = UserRegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.is_staff = False
        user.is_superuser = False
        user.save()
        messages.success(request, 'Account created successfully. Please sign in.')
        return redirect('customer_login')

    return render(request, 'aviation/customer/register.html', {'form': form})


@login_required(login_url='portal_login')
def admin_portal_dashboard(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    context = {
        'airport_count': _nepal_airports().count(),
        'flight_count': Flight.objects.count(),
        'notice_count': AviationNotice.objects.count(),
        'weather_count': AirportWeather.objects.count(),
        'message_count': PassengerMessage.objects.count(),
        'recent_messages': PassengerMessage.objects.all()[:5],
    }
    return render(request, 'aviation/admin/dashboard.html', context)


@login_required(login_url='portal_login')
def admin_portal_airports(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    query = request.GET.get('q', '').strip()[:100]
    airports = Airport.objects.all()
    if query:
        airports = airports.filter(
            Q(name__icontains=query)
            | Q(iata_code__icontains=query)
            | Q(icao_code__icontains=query)
            | Q(location__icontains=query)
            | Q(province__icontains=query)
            | Q(country__icontains=query)
        )

    page_obj = Paginator(airports, 20).get_page(request.GET.get('page'))
    return render(request, 'aviation/admin/airports.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_airport_create(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    form = AirportForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        airport = form.save()
        messages.success(request, f'{airport} was added.')
        return redirect('portal_airports')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Add airport',
        'section_title': 'AIRPORT MANAGEMENT',
        'section': 'airports',
        'back_url': 'portal_airports',
        'save_label': 'Save airport',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_airport_edit(request, airport_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    airport = get_object_or_404(Airport, pk=airport_id)
    form = AirportForm(request.POST or None, instance=airport)
    if request.method == 'POST' and form.is_valid():
        airport = form.save()
        messages.success(request, f'{airport} was updated.')
        return redirect('portal_airports')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Edit airport',
        'section_title': 'AIRPORT MANAGEMENT',
        'section': 'airports',
        'back_url': 'portal_airports',
        'save_label': 'Save airport',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_airport_delete(request, airport_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    airport = get_object_or_404(Airport, pk=airport_id)
    is_used = airport.departures.exists() or airport.arrivals.exists()
    if request.method == 'POST':
        try:
            airport.delete()
        except ProtectedError:
            messages.error(request, 'This airport is used by a flight and cannot be deleted until that flight is removed or updated.')
        else:
            messages.success(request, f'{airport} was deleted.')
        return redirect('portal_airports')
    return render(request, 'aviation/admin/record_confirm_delete.html', {
        'record_label': str(airport),
        'section_title': 'AIRPORT MANAGEMENT',
        'section': 'airports',
        'back_url': 'portal_airports',
        'delete_label': 'Delete airport',
        'warning': 'This airport is used by one or more flights and cannot be deleted.' if is_used else '',
        'can_delete': not is_used,
    })


@login_required(login_url='portal_login')
def admin_portal_notices(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    query = request.GET.get('q', '').strip()[:100]
    notices = AviationNotice.objects.select_related('airport', 'created_by')
    if query:
        notices = notices.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(airport__name__icontains=query)
            | Q(airport__iata_code__icontains=query)
            | Q(notice_type__icontains=query)
        )

    page_obj = Paginator(notices, 20).get_page(request.GET.get('page'))
    return render(request, 'aviation/admin/notices.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_notice_create(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    form = AviationNoticeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        notice = form.save(commit=False)
        notice.created_by = request.user
        notice.save()
        messages.success(request, f'{notice.title} was added.')
        return redirect('portal_notices')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Add aviation notice',
        'section_title': 'NOTICE MANAGEMENT',
        'section': 'notices',
        'back_url': 'portal_notices',
        'save_label': 'Save notice',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_notice_edit(request, notice_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    notice = get_object_or_404(AviationNotice, pk=notice_id)
    form = AviationNoticeForm(request.POST or None, instance=notice)
    if request.method == 'POST' and form.is_valid():
        notice = form.save(commit=False)
        if notice.created_by_id is None:
            notice.created_by = request.user
        notice.save()
        messages.success(request, f'{notice.title} was updated.')
        return redirect('portal_notices')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Edit aviation notice',
        'section_title': 'NOTICE MANAGEMENT',
        'section': 'notices',
        'back_url': 'portal_notices',
        'save_label': 'Save notice',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_notice_delete(request, notice_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    notice = get_object_or_404(AviationNotice, pk=notice_id)
    if request.method == 'POST':
        title = notice.title
        notice.delete()
        messages.success(request, f'{title} was deleted.')
        return redirect('portal_notices')
    return render(request, 'aviation/admin/record_confirm_delete.html', {
        'record_label': notice.title,
        'section_title': 'NOTICE MANAGEMENT',
        'section': 'notices',
        'back_url': 'portal_notices',
        'delete_label': 'Delete notice',
        'can_delete': True,
    })


@login_required(login_url='portal_login')
def admin_portal_weather(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    query = request.GET.get('q', '').strip()[:100]
    weather_records = AirportWeather.objects.select_related('airport')
    if query:
        weather_records = weather_records.filter(
            Q(airport__name__icontains=query)
            | Q(airport__iata_code__icontains=query)
            | Q(airport__icao_code__icontains=query)
            | Q(weather_condition__icontains=query)
        )

    page_obj = Paginator(weather_records, 20).get_page(request.GET.get('page'))
    return render(request, 'aviation/admin/weather.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_weather_create(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    form = AirportWeatherForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        record = form.save()
        messages.success(request, f'Weather for {record.airport} was added.')
        return redirect('portal_weather')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Add airport weather',
        'section_title': 'AIRPORT WEATHER',
        'section': 'weather',
        'back_url': 'portal_weather',
        'save_label': 'Save weather record',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_weather_edit(request, weather_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    record = get_object_or_404(AirportWeather, pk=weather_id)
    form = AirportWeatherForm(request.POST or None, instance=record)
    if request.method == 'POST' and form.is_valid():
        record = form.save()
        messages.success(request, f'Weather for {record.airport} was updated.')
        return redirect('portal_weather')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Edit airport weather',
        'section_title': 'AIRPORT WEATHER',
        'section': 'weather',
        'back_url': 'portal_weather',
        'save_label': 'Save weather record',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_weather_delete(request, weather_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    record = get_object_or_404(AirportWeather, pk=weather_id)
    if request.method == 'POST':
        record_label = str(record)
        record.delete()
        messages.success(request, f'{record_label} was deleted.')
        return redirect('portal_weather')
    return render(request, 'aviation/admin/record_confirm_delete.html', {
        'record_label': str(record),
        'section_title': 'AIRPORT WEATHER',
        'section': 'weather',
        'back_url': 'portal_weather',
        'delete_label': 'Delete weather record',
        'can_delete': True,
    })


@login_required(login_url='portal_login')
def admin_portal_flights(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    query = request.GET.get('q', '').strip()[:100]
    flight_type = request.GET.get('type', 'all')
    if flight_type not in {'all', 'domestic', 'international'}:
        flight_type = 'all'

    time_period = request.GET.get('period', 'all')
    valid_periods = {'all', 'morning', 'afternoon', 'evening', 'night', 'midnight'}
    if time_period not in valid_periods:
        time_period = 'all'

    flights = Flight.objects.select_related('origin', 'destination')
    if flight_type == 'domestic':
        flights = flights.filter(origin__country='Nepal', destination__country='Nepal')
    elif flight_type == 'international':
        flights = (
            flights
            .filter(Q(origin__country='Nepal') | Q(destination__country='Nepal'))
            .exclude(origin__country='Nepal', destination__country='Nepal')
        )

    if time_period != 'all':
        period_map = {
            'morning': (5, 12),
            'afternoon': (12, 17),
            'evening': (17, 21),
            'night': (21, 24),
            'midnight': (0, 5),
        }
        start_hour, end_hour = period_map[time_period]
        if time_period == 'midnight':
            flights = flights.filter(
                Q(scheduled_at__hour__gte=start_hour) | Q(scheduled_at__hour__lt=end_hour)
            )
        else:
            flights = flights.filter(scheduled_at__hour__gte=start_hour, scheduled_at__hour__lt=end_hour)

    if query:
        flights = flights.filter(
            Q(airline__icontains=query)
            | Q(flight_number__icontains=query)
            | Q(aircraft_type__icontains=query)
            | Q(origin__name__icontains=query)
            | Q(origin__iata_code__icontains=query)
            | Q(destination__name__icontains=query)
            | Q(destination__iata_code__icontains=query)
        )

    page_obj = Paginator(flights, 20).get_page(request.GET.get('page'))
    return render(request, 'aviation/admin/flights.html', {
        'page_obj': page_obj,
        'query': query,
        'flight_type': flight_type,
        'time_period': time_period,
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_flight_create(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    form = FlightForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        flight = form.save()
        messages.success(request, f'{flight} was added.')
        return redirect('portal_flights')
    return render(request, 'aviation/admin/flight_form.html', {
        'form': form,
        'page_title': 'Add flight',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_flight_edit(request, flight_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    flight = get_object_or_404(Flight, pk=flight_id)
    form = FlightForm(request.POST or None, instance=flight)
    if request.method == 'POST' and form.is_valid():
        flight = form.save()
        messages.success(request, f'{flight} was updated.')
        return redirect('portal_flights')
    return render(request, 'aviation/admin/flight_form.html', {
        'form': form,
        'flight': flight,
        'page_title': 'Edit flight',
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_flight_delete(request, flight_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    flight = get_object_or_404(Flight, pk=flight_id)
    if request.method == 'POST':
        flight_label = str(flight)
        flight.delete()
        messages.success(request, f'{flight_label} was deleted.')
        return redirect('portal_flights')
    return render(request, 'aviation/admin/flight_confirm_delete.html', {'flight': flight})


@login_required(login_url='portal_login')
def admin_portal_messages(request):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    query = request.GET.get('q', '').strip()[:100]
    passenger_messages = PassengerMessage.objects.select_related('user', 'responded_by')
    if query:
        passenger_messages = passenger_messages.filter(
            Q(subject__icontains=query)
            | Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(category__icontains=query)
            | Q(status__icontains=query)
            | Q(message__icontains=query)
            | Q(response__icontains=query)
            | Q(responded_by__username__icontains=query)
        )

    page_obj = Paginator(passenger_messages, 20).get_page(request.GET.get('page'))
    return render(request, 'aviation/admin/messages.html', {
        'page_obj': page_obj,
        'query': query,
    })


@login_required(login_url='portal_login')
@require_http_methods(['GET', 'POST'])
def admin_portal_message_respond(request, message_id):
    if not request.user.is_active or not request.user.is_staff:
        return HttpResponseForbidden('Staff access is required.')

    passenger_message = get_object_or_404(PassengerMessage, pk=message_id)
    form = PassengerMessageResponseForm(request.POST or None, instance=passenger_message)
    if request.method == 'POST' and form.is_valid():
        passenger_message = form.save(commit=False)
        if passenger_message.status == PassengerMessage.Status.PENDING:
            passenger_message.status = PassengerMessage.Status.RESPONDED
        passenger_message.responded_by = request.user
        passenger_message.responded_at = timezone.now()
        passenger_message.save()
        messages.success(request, f'Response to {passenger_message.name} was saved.')
        return redirect('portal_messages')
    return render(request, 'aviation/admin/record_form.html', {
        'form': form,
        'page_title': 'Respond to passenger message',
        'section_title': 'PASSENGER MESSAGE',
        'section': 'messages',
        'back_url': 'portal_messages',
        'save_label': 'Save response',
    })


@login_required(login_url='portal_login')
@require_http_methods(["GET", "POST"])
def admin_portal_logout(request):
    is_staff = request.user.is_staff
    logout(request)
    if is_staff:
        return redirect('portal_login')
    return redirect('home')
