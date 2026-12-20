from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone


class Airport(models.Model):
    class Province(models.TextChoices):
        KOSHI = 'Koshi', 'Koshi'
        MADHESH = 'Madhesh', 'Madhesh'
        BAGMATI = 'Bagmati', 'Bagmati'
        GANDAKI = 'Gandaki', 'Gandaki'
        LUMBINI = 'Lumbini', 'Lumbini'
        KARNALI = 'Karnali', 'Karnali'
        SUDURPASHCHIM = 'Sudurpashchim', 'Sudurpashchim'

    name = models.CharField(max_length=150)
    iata_code = models.CharField(max_length=3, blank=True)
    icao_code = models.CharField(max_length=4, blank=True)
    location = models.CharField(max_length=200)
    province = models.CharField(max_length=50, choices=Province.choices, blank=True)
    description = models.TextField(blank=True)
    country = models.CharField(max_length=80, default='Nepal')
    phone = models.CharField('Contact Number', max_length=120, blank=True)
    email = models.EmailField(blank=True)
    services = models.TextField(blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        blank=True,
        null=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        blank=True,
        null=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.iata_code})' if self.iata_code else self.name


class AirportWeather(models.Model):
    airport = models.ForeignKey(Airport, related_name='weather_records', on_delete=models.CASCADE)
    temperature = models.DecimalField(
        'Temperature (°C)',
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(-60), MaxValueValidator(60)],
    )
    weather_condition = models.CharField(max_length=100)
    wind_speed = models.DecimalField(
        'Wind speed (km/h)',
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    visibility = models.DecimalField(
        'Visibility (km)',
        max_digits=7,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    humidity = models.DecimalField(
        'Humidity (%)',
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    recorded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self):
        return f'{self.airport} — {self.weather_condition}'


class Flight(models.Model):
    # Typical aircraft operated on Nepal routes, used when importing flights
    # and backfilling records that have no aircraft type yet.
    AIRCRAFT_BY_AIRLINE = {
        'Buddha Air': 'ATR 72-500',
        'Yeti Airlines': 'ATR 72-500'
    }

    @classmethod
    def aircraft_type_for(cls, airline, origin=None, destination=None):
        if airline == 'Shree Airlines':
            route_codes = {
                getattr(origin, 'iata_code', origin),
                getattr(destination, 'iata_code', destination),
            }
            if 'PHH' in route_codes:
                return 'Bombardier Dash 8 Q400'
            return 'Bombardier CRJ-200'
        return cls.AIRCRAFT_BY_AIRLINE.get(airline, '')

    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'Scheduled'
        IN_FLIGHT = 'in_flight', 'Departed'
        DELAYED = 'delayed', 'Delayed'
        CANCELLED = 'cancelled', 'Cancelled'
        LANDED = 'landed', 'Landed'

    airline = models.CharField(max_length=120)
    flight_number = models.CharField(max_length=20)
    aircraft_type = models.CharField(max_length=100, blank=True, default='')
    gate = models.CharField(max_length=20, blank=True, default='')
    origin = models.ForeignKey(Airport, related_name='departures', on_delete=models.PROTECT)
    destination = models.ForeignKey(Airport, related_name='arrivals', on_delete=models.PROTECT)
    scheduled_at = models.DateTimeField('Scheduled departure')
    scheduled_arrival_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f'{self.airline} {self.flight_number}'

    @property
    def flight_date(self):
        return timezone.localdate(self.scheduled_at) if self.scheduled_at else None

    @property
    def estimated_status(self):
        if self.status in (self.Status.DELAYED, self.Status.CANCELLED):
            return self.status

        now = timezone.now()
        if now < self.scheduled_at:
            return self.Status.SCHEDULED
        if self.scheduled_arrival_at and now >= self.scheduled_arrival_at:
            return self.Status.LANDED
        return self.Status.IN_FLIGHT

    @property
    def estimated_status_display(self):
        return self.Status(self.estimated_status).label


class AviationNotice(models.Model):
    class NoticeType(models.TextChoices):
        GENERAL = 'general', 'General'
        WEATHER = 'weather', 'Weather'
        OPERATIONAL = 'operational', 'Operational'
        SCHEDULE = 'schedule', 'Schedule Change'
        SAFETY = 'safety', 'Safety'

    airport = models.ForeignKey(
        Airport,
        related_name='aviation_notices',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    notice_type = models.CharField(
        max_length=20,
        choices=NoticeType.choices,
        default=NoticeType.GENERAL,
    )
    published_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField('Expiry Date', blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='aviation_notices',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ['-published_at']

    def clean(self):
        super().clean()
        if self.expires_at and self.published_at and self.expires_at <= self.published_at:
            raise ValidationError({'expires_at': 'Expiry date must be after the published date.'})

    def __str__(self):
        return self.title


class PassengerMessage(models.Model):
    class Category(models.TextChoices):
        ENQUIRY = 'enquiry', 'Enquiry'
        COMPLAINT = 'complaint', 'Complaint'
        FEEDBACK = 'feedback', 'Feedback'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        RESPONDED = 'responded', 'Responded'
        CLOSED = 'closed', 'Closed'

    subject = models.CharField(max_length=150)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    category = models.CharField(max_length=12, choices=Category.choices)
    message = models.TextField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='passenger_messages',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )
    rating = models.PositiveSmallIntegerField(
        'Rating (1-5)',
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    response = models.TextField(blank=True, default='')
    responded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='passenger_message_responses',
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )
    responded_at = models.DateTimeField(blank=True, null=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.PENDING,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = 'Passenger Message'
        verbose_name_plural = 'Passenger Message'

    def clean(self):
        super().clean()
        if (
            self.responded_at
            and self.submitted_at
            and self.responded_at < self.submitted_at
        ):
            raise ValidationError({'responded_at': 'Responded date must not be before the submitted date.'})

    def __str__(self):
        return f'{self.get_category_display()} from {self.name}'
