import logging
from datetime import datetime, timedelta

import requests
from django.core.management.base import BaseCommand
from django.utils import timezone

from aviation.models import Airport, Flight

logger = logging.getLogger(__name__)

OPENSKY_BASE = "https://opensky-network.org/api/flights"

NEPAL_AIRPORTS_ICAO = [
    "VNKT",  # Tribhuvan International Airport
    "VNPR",  # Pokhara International Airport
    "VNBW",  # Gautam Buddha International Airport
    "VNVT",  # Biratnagar Airport
    "VNSI",  # Simara Airport
    "VNNG",  # Nepalgunj Airport
    "VNJP",  # Janakpur Airport
    "VNDH",  # Dhangadhi Airport
    "VNSK",  # Surkhet Airport
]

AIRLINE_MAP = {
    "RNA": "Nepal Airlines",
    "BAI": "Buddha Air",
    "YET": "Yeti Airlines",
    "SHA": "Shree Airlines",
    "SRB": "Shree Airlines",
    "HYA": "Himalaya Airlines",
    "HIM": "Himalaya Airlines",
    "GHT": "Guna Airlines",
    "FZA": "FitsAir",
    "QTR": "Qatar Airways",
    "DRK": "Drukair",
    "ANB": "Air India",
    "AIC": "Air India",
    "IAD": "IndiGo",
    "IGO": "IndiGo",
    "SLK": "Srilankan Airlines",
    "THY": "Turkish Airlines",
    "KFA": "Korean Air",
    "KAL": "Korean Air",
    "CES": "China Eastern",
    "CCA": "Air China",
    "CSN": "China Southern",
    "THA": "Thai Airways",
    "SIA": "Singapore Airlines",
    "MAS": "Malaysia Airlines",
    "JAL": "Japan Airlines",
    "CPA": "Cathay Pacific",
    "UAE": "Emirates",
    "ETD": "Etihad Airways",
    "QTR": "Qatar Airways",
    "BAW": "British Airways",
    "DLH": "Lufthansa",
    "AFR": "Air France",
    "KLM": "KLM",
    "SWR": "Swiss",
    "ANA": "All Nippon Airways",
    "JAL": "Japan Airlines",
    "SVA": "Saudia",
    "KAC": "Kuwait Airways",
    "GFA": "Gulf Air",
    "OMA": "Oman Air",
    "SWR": "Swiss",
    "AEE": "Aegean Airlines",
    "LOT": "LOT Polish Airlines",
    "AZA": "Alitalia",
    "AUA": "Austrian Airlines",
    "SAS": "SAS",
    "FIN": "Finnair",
    "IBE": "Iberia",
    "VLG": "Vueling",
    "RYR": "Ryanair",
    "EZY": "easyJet",
    "WZZ": "Wizz Air",
}


def get_airline_name(icao24, callsign):
    if callsign and len(callsign) >= 3:
        prefix = callsign[:3].upper()
        if prefix in AIRLINE_MAP:
            return AIRLINE_MAP[prefix]
    return "Unknown"


def fetch_opensky_flights(airport_icao, begin, end, flight_type):
    url = f"{OPENSKY_BASE}/{flight_type}"
    params = {"airport": airport_icao, "begin": int(begin.timestamp()), "end": int(end.timestamp())}
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code == 429:
            logger.warning("Rate limited by OpenSky API")
            return []
        response.raise_for_status()
        return response.json() or []
    except requests.RequestException as e:
        logger.error(f"Failed to fetch {flight_type} for {airport_icao}: {e}")
        return []


class Command(BaseCommand):
    help = "Fetch real-time flight data from OpenSky Network for Nepal airports"

    def add_arguments(self, parser):
        parser.add_argument(
            "--hours",
            type=int,
            default=24,
            help="Hours of flight data to fetch (default: 24)",
        )
        parser.add_argument(
            "--airport",
            type=str,
            help="Specific airport ICAO code (default: all major Nepal airports)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview flights without saving to database",
        )

    def handle(self, *args, **options):
        hours = options["hours"]
        airport_filter = options["airport"]
        dry_run = options["dry_run"]

        end_time = timezone.now()
        begin_time = end_time - timedelta(hours=hours)

        airports = NEPAL_AIRPORTS_ICAO
        if airport_filter:
            airports = [airport_filter.upper()]

        self.stdout.write(f"Fetching flights from {begin_time} to {end_time} for {len(airports)} airports...")

        total_created = 0
        total_skipped = 0

        for icao in airports:
            airport_obj = Airport.objects.filter(icao_code=icao).first()
            if not airport_obj:
                self.stdout.write(f"  Skipping {icao}: not in database")
                continue

            self.stdout.write(f"  Processing {airport_obj.name} ({icao})...")

            for flight_type in ("departure", "arrival"):
                flights_data = fetch_opensky_flights(icao, begin_time, end_time, flight_type)
                self.stdout.write(f"    {flight_type.capitalize()}: {len(flights_data)} flights from OpenSky")

                for data in flights_data:
                    try:
                        callsign = (data.get("callsign") or "").strip()
                        icao24 = data.get("icao24", "")
                        first_seen = data.get("firstSeen")
                        last_seen = data.get("lastSeen")
                        est_departure_airport = data.get("estDepartureAirport")
                        est_arrival_airport = data.get("estArrivalAirport")

                        if not callsign or not first_seen:
                            continue

                        scheduled_at = datetime.fromtimestamp(first_seen, tz=timezone.utc)
                        scheduled_arrival_at = datetime.fromtimestamp(last_seen, tz=timezone.utc) if last_seen else None

                        if flight_type == "departure":
                            origin_icao = est_departure_airport or icao
                            dest_icao = est_arrival_airport
                        else:
                            origin_icao = est_departure_airport
                            dest_icao = est_arrival_airport or icao

                        origin = Airport.objects.filter(icao_code=origin_icao).first() if origin_icao else None
                        destination = Airport.objects.filter(icao_code=dest_icao).first() if dest_icao else None

                        if not origin or not destination:
                            continue

                        airline = get_airline_name(icao24, callsign)
                        flight_number = callsign

                        if Flight.objects.filter(flight_number=flight_number, scheduled_at=scheduled_at, origin=origin).exists():
                            total_skipped += 1
                            continue

                        if dry_run:
                            self.stdout.write(
                                f"      Would create: {airline} {flight_number} "
                                f"{origin.iata_code}->{destination.iata_code} at {scheduled_at.strftime('%Y-%m-%d %H:%M')}"
                            )
                        else:
                            Flight.objects.create(
                                airline=airline,
                                flight_number=flight_number,
                                aircraft_type=Flight.aircraft_type_for(airline, origin, destination),
                                origin=origin,
                                destination=destination,
                                scheduled_at=scheduled_at,
                                scheduled_arrival_at=scheduled_arrival_at,
                                status=Flight.Status.SCHEDULED,
                            )
                            total_created += 1

                    except Exception as e:
                        logger.error(f"Error processing flight data: {e}")
                        continue

        if dry_run:
            self.stdout.write(self.style.SUCCESS(f"\nDry run complete. Would create {total_created} new flights."))
        else:
            self.stdout.write(self.style.SUCCESS(f"\nDone! Created {total_created} new flights, skipped {total_skipped} duplicates."))