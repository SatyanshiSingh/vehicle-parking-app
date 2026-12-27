# Vehicle Parking App

A web app for running 4-wheeler parking lots. An admin sets up the lots; users find one, book a spot, park and pay by the hour.

It follows the *Vehicle Parking App – V1* brief from the Modern Application Development I course (IIT Madras BS programme).

![Admin dashboard with revenue, live lot status and the latest bookings](docs/images/admin-dashboard.jpg)

## Features

**Admin**
- Add, edit and delete parking lots. Spots are created from the lot's size.
- See every spot as available, reserved or occupied, with vehicle and customer details.
- Search by location, pin code, vehicle or user.
- See revenue, free spots and the latest bookings on one dashboard, with charts by day and by lot.

**User**
- Register, log in and edit a profile.
- Find a lot by location or pin code and book it. The app gives you the first free spot.
- Mark the vehicle as parked, then release the spot and see the cost.
- See past bookings and a spending summary.

![Parking lots drawn as bays, with cars on the occupied spots](docs/images/admin-lots.jpg)

![A user's open bookings and the lots they can book](docs/images/user-parking.jpg)

## Run it

You need Python 3.10 or newer. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

Open http://127.0.0.1:5000. The database and admin account are created on the first run.

| | Email | Password |
|---|---|---|
| Admin | `admin@parking.local` | `admin123` |

These details are for local demos only. The login page fills them in when you pick the Admin card, until you change the password. To use others, set `ADMIN_EMAIL` and `ADMIN_PASSWORD` before the first run.

To add sample lots, users and bookings, run `.venv\Scripts\python seed_demo.py`. The login page then lists the sample drivers; pick one to fill in its login.

The pages load Bootstrap, Phosphor icons, Chart.js and fonts from a CDN, so you need an internet connection for the full design.

## Put it online

The app uses a local SQLite file, or a Postgres database when `DATABASE_URL` is set. To run it on Vercel:

1. Import the repository. Vercel finds `app.py` by itself.
2. Set `SECRET_KEY` (a long random text), `ADMIN_EMAIL` and `ADMIN_PASSWORD`.
3. Add a Postgres database from the Storage tab, which sets `DATABASE_URL`, and redeploy.

An online database has no default admin password, so the app won't start until you set one.

## Tests

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

They use SQLite. To run them on Postgres, set `TEST_DATABASE_URL` to an empty database (`postgresql+psycopg://…`); its tables are deleted afterwards.

## How it works

- **No double bookings.** A spot is claimed only if it's still free, and a unique index allows one open booking per spot and per vehicle. A test has eight people race for three spots.
- **Pricing.** Charging starts when the vehicle is parked. Each started hour counts as a full hour, at the price from when the spot was booked.
- **Indian time.** Times are stored in UTC and shown in Indian time, wherever the app runs.
- **History is kept.** Deleted lots and spots are hidden, not erased, so past bookings and revenue stay correct.

```mermaid
erDiagram
    users ||--o{ reservations : makes
    parking_lots ||--o{ parking_spots : contains
    parking_spots ||--o{ reservations : "is booked in"
    users {
        int id PK
        string email UK
        string password_hash
        string full_name
        string address
        string pin_code
        string role "admin or user"
        datetime created_at
    }
    parking_lots {
        int id PK
        string prime_location_name
        string address
        string pin_code
        int price_per_hour
        int maximum_number_of_spots
        bool is_active
        datetime created_at
    }
    parking_spots {
        int id PK
        int lot_id FK
        int number
        string status "A, R or O"
        bool is_active
    }
    reservations {
        int id PK
        int spot_id FK
        int user_id FK
        string vehicle_number
        string status
        datetime booked_at
        datetime parking_timestamp
        datetime leaving_timestamp
        int price_per_hour
        int total_cost
    }
```

## API

Read-only JSON. It uses the website's login session.

| Endpoint | Who | Returns |
|---|---|---|
| `GET /api/lots?q=` | Anyone logged in | Lots, optionally filtered by place or pin code |
| `GET /api/lots/<id>` | Anyone logged in | One lot |
| `GET /api/spots?lot_id=&status=` | Admin | Spots, optionally filtered |
| `GET /api/summary` | Anyone logged in | Chart data for your role |

## Project layout

```
app.py              starts the app
seed_demo.py        adds sample data
parking/
  models.py         database tables
  services/         booking, billing, lot and search rules
  routes/           pages and API
  templates/        Jinja2 pages
  static/           CSS, pictures and chart script
tests/
```

## Known limits

- A reserved spot is held until the user parks or cancels. It doesn't expire.
- Costs are only recorded. The app doesn't take payments.
