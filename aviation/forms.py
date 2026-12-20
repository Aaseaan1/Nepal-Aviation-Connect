from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import Airport, AirportWeather, AviationNotice, Flight, PassengerMessage


class UserRegistrationForm(UserCreationForm):
    full_name = forms.CharField(label='Full Name', max_length=150, required=False)
    email = forms.EmailField(label='Email', required=False)

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('full_name', 'username', 'email')


class AirportTextChoiceField(forms.ModelChoiceField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', forms.TextInput(attrs={
            'class': 'form-control',
            'autocomplete': 'off',
            'placeholder': 'Airport name, IATA or ICAO code',
        }))
        super().__init__(*args, **kwargs)

    def prepare_value(self, value):
        if isinstance(value, Airport):
            return value.iata_code or value.icao_code or value.name
        return super().prepare_value(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None

        value = str(value).strip()
        matches = list(
            self.queryset.filter(
                Q(name__iexact=value)
                | Q(iata_code__iexact=value)
                | Q(icao_code__iexact=value)
            )[:2]
        )
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValidationError(
                'That airport name or code matches multiple directory entries; use a unique IATA or ICAO code.',
                code='ambiguous',
            )
        raise ValidationError(
            'Enter an airport name, IATA code, or ICAO code from the Airport Directory.',
            code='invalid_choice',
        )


class FlightForm(forms.ModelForm):
    origin = AirportTextChoiceField(
        queryset=Airport.objects.all(),
        label='From',
    )
    destination = AirportTextChoiceField(
        queryset=Airport.objects.all(),
        label='To',
    )

    class Meta:
        model = Flight
        fields = [
            'airline',
            'flight_number',
            'aircraft_type',
            'gate',
            'origin',
            'destination',
            'scheduled_at',
            'scheduled_arrival_at',
            'status',
        ]
        labels = {
            'flight_number': 'Flight No',
            'aircraft_type': 'Aircraft Type (optional)',
            'gate': 'Gate',
            'origin': 'From',
            'destination': 'To',
            'scheduled_at': 'Departure Time',
            'scheduled_arrival_at': 'Arrival Time (optional)',
            'status': 'Flight Status',
        }
        widgets = {
            'airline': forms.TextInput(attrs={'class': 'form-control'}),
            'flight_number': forms.TextInput(attrs={'class': 'form-control'}),
            'aircraft_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ATR 72, Airbus A320'}),
            'gate': forms.TextInput(attrs={'class': 'form-control'}),
            'scheduled_at': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'scheduled_arrival_at': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class AirportForm(forms.ModelForm):
    class Meta:
        model = Airport
        fields = [
            'name',
            'iata_code',
            'icao_code',
            'location',
            'province',
            'country',
            'phone',
            'email',
            'description',
            'services',
            'latitude',
            'longitude',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'iata_code': forms.TextInput(attrs={'class': 'form-control'}),
            'icao_code': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'province': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'services': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
        }


class AirportWeatherForm(forms.ModelForm):
    airport = AirportTextChoiceField(
        queryset=Airport.objects.all(),
        label='Airport',
    )

    class Meta:
        model = AirportWeather
        fields = [
            'airport',
            'temperature',
            'weather_condition',
            'wind_speed',
            'visibility',
            'humidity',
            'recorded_at',
        ]
        labels = {
            'temperature': 'Temperature (°C)',
            'weather_condition': 'Weather Condition',
            'wind_speed': 'Wind Speed (km/h)',
            'visibility': 'Visibility (km)',
            'humidity': 'Humidity (%)',
            'recorded_at': 'Recorded At',
        }
        widgets = {
            'temperature': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any'}),
            'weather_condition': forms.TextInput(attrs={'class': 'form-control'}),
            'wind_speed': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any', 'min': '0'}),
            'visibility': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any', 'min': '0'}),
            'humidity': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any', 'min': '0', 'max': '100'}),
            'recorded_at': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
        }


class AviationNoticeForm(forms.ModelForm):
    airport = AirportTextChoiceField(
        queryset=Airport.objects.all(),
        label='Airport (optional)',
        required=False,
    )

    class Meta:
        model = AviationNotice
        fields = ['airport', 'title', 'description', 'notice_type', 'expires_at', 'is_published']
        labels = {
            'description': 'Description',
            'notice_type': 'Notice Type',
            'expires_at': 'Expiry Date (optional)',
        }
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 7}),
            'notice_type': forms.Select(attrs={'class': 'form-select'}),
            'expires_at': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'class': 'form-control', 'type': 'datetime-local'},
            ),
            'is_published': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PassengerMessageForm(forms.ModelForm):
    class Meta:
        model = PassengerMessage
        fields = ['subject', 'name', 'email', 'category', 'rating', 'message']
        labels = {
            'subject': 'Subject',
            'rating': 'Rating (optional)',
        }
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Brief subject or question'}),
            'rating': forms.Select(
                choices=[('', 'No rating')] + [(value, f'{value} star{"s" if value > 1 else ""}') for value in range(1, 6)],
            ),
            'message': forms.Textarea(attrs={'rows': 5}),
        }


class PassengerMessageResponseForm(forms.ModelForm):
    response = forms.CharField(
        label='Response',
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 7, 'placeholder': 'Write the response to this passenger message'}),
    )

    class Meta:
        model = PassengerMessage
        fields = ['response', 'status']
        labels = {
            'response': 'Response',
            'status': 'Status',
        }
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
