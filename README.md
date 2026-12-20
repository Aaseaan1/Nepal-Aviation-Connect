# Nepal Aviation Connect

A Django project starter for the Nepal aviation information and passenger-support proposal. It includes airport records for the 55 airports listed by CAAN and a public directory highlighting 17 selected airports, administrator-managed flight and notice records, and a passenger message form backed by SQLite.

## Database

SQLite only (`db.sqlite3`, via Django's built-in `django.db.backends.sqlite3` backend). No MySQL server or driver (`mysqlclient`/`PyMySQL`) is required. Run `python3 manage.py migrate` to create/update the database file. Back it up by copying `db.sqlite3` (plus `db.sqlite3-wal`/`db.sqlite3-shm` while the server is running), or with `sqlite3 db.sqlite3 ".backup backup.sqlite3"`.

## Run locally

```bash
python3 -m pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Create a staff account with `python3 manage.py createsuperuser`, then sign in at `/admin/` to use the custom Admin Portal. Manage airports at `/admin/airports/`, flights at `/admin/flights/`, and notices at `/admin/notices/`; each supports creating, editing, and deleting records. Each aviation notice stores an optional linked airport, title, description, notice type (general, weather, operational, schedule change, or safety), published date, expiry date, and the staff user who created it; expired notices are hidden from public pages. Each flight record stores its departure and arrival airports, flight number, airline, aircraft type, departure and arrival times, flight status, and flight date derived from the departure time. Flight records can also be searched and filtered by domestic or international route. Type an Airport Directory name, IATA code, or ICAO code into the From and To fields. The Passenger Message inbox at `/admin/messages/` is searchable and paginated. Passenger messages/feedback store the submitting user when signed in, an optional 1–5 rating, and staff responses with responded-by user and responded-at time recorded from the inbox; each query moves through Pending, Responded, and Closed statuses. The former Django admin URLs redirect to the custom portal. User accounts use a custom user model storing full name, email, hashed password, role (Passenger, Staff, or Admin, kept in step with the staff/superuser flags), date joined, and active status.

Airport contacts, services, coordinates, flights, and notices can be maintained in the custom Admin Portal. Each airport record stores its name, IATA/ICAO codes, location, province, contact number, email, services, and description. The public airport directory and search include those records; the interactive map uses Leaflet and OpenStreetMap tiles. Airport weather records (temperature, weather condition, wind speed, visibility, humidity, and recorded-at time, linked to an airport) can be maintained at `/admin/weather/`; the latest recorded weather for an airport is shown on `/weather/`, and airports without a stored record fetch current conditions — including visibility — from Open-Meteo when the page is opened. Weather and map services require an internet connection and are informational only, not for operational flight decisions. Flight records remain manually maintained with no live feed. Public statuses are estimated from scheduled departure and arrival times; delays and cancellations require manual updates.

The directory includes airports marked in the records as not currently in operation. Its compact airport tiles expand to show saved contact, location, province, services, and description details. The map and weather pages use airports with coordinates.

The public Flights page groups domestic records into morning, afternoon, evening, night, and midnight sections using Nepal local departure time. The Admin flight list can still filter records by domestic or international route.

The initial airport contact and facilities summaries come from the airport authorities' published pages: [Tribhuvan International Airport](https://www.tiairport.com.np/airport-facilities), [Pokhara International Airport](https://pia.caanepal.gov.np/facilities-list), and [Gautam Buddha International Airport](https://gbia.caanepal.gov.np/). Verify contact details before relying on them.

## Aviation information sources

The Flights page links to these sources for official notices and independently maintained live flight information. Flight data is not automatically imported into this project.

- Civil Aviation Authority of Nepal. (n.d.). [Official website](https://caanepal.gov.np/). *(Civil Aviation Authority of Nepal, n.d.)*
- Civil Aviation Authority of Nepal. (n.d.). [Airport profiles](https://caanepal.gov.np/airports/airport-profiles). *(Civil Aviation Authority of Nepal, n.d.)*
- Tribhuvan International Airport. (n.d.). [Flight information](https://tiairport.com.np/flight-information). *(Tribhuvan International Airport, n.d.)*
- Flightradar24 AB. (n.d.). [Live flight tracker and KTM airport activity](https://www.flightradar24.com/data/airports/ktm). *(Flightradar24 AB, n.d.)*
- FlightAware LLC. (n.d.). [Tribhuvan International Airport activity](https://www.flightaware.com/live/airport/VNKT). *(FlightAware LLC, n.d.)*

Do not use Django's development server or generated development settings in production.
