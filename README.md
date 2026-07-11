# Hospital Appointment Slot and Queue API

This function-based Django REST Framework API manages hospital consultation services, appointment slots, customer bookings, cancellations, daily queues, and dashboard statistics.

## Setup

1. Create and activate a virtual environment.
2. Run `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set a secure `SECRET_KEY`.
4. For local development, set `DB_ENGINE=sqlite`. Set `DB_ENGINE=mysql` and MySQL credentials when using MySQL.
5. Run `python manage.py migrate`.
6. Create an admin with `python manage.py createsuperuser`.
7. Run `python manage.py runserver`.

## Local Admin Account

Use the Django admin panel at `http://127.0.0.1:8000/admin/` with the following local development account:

- Username: `admin`
- Password: `admin`

## Endpoints

- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/auth/token/refresh/`
- `GET /api/services/`
- `POST /api/admin/services/`
- `PATCH /api/admin/services/{id}/`
- `POST /api/admin/slots/`
- `GET /api/services/{id}/available-slots/?date=YYYY-MM-DD&page=1`
- `POST /api/bookings/` with `{"slot_id": 10}`
- `GET /api/bookings/my/`
- `GET /api/bookings/{id}/`
- `POST /api/bookings/{id}/cancel/`
- `GET /api/admin/bookings/`
- `GET /api/admin/queue/?date=YYYY-MM-DD`
- `GET /api/admin/dashboard/`

Use `Authorization: Bearer <access_token>` for protected endpoints. Admin endpoints require a Django staff user.

## Swagger Documentation

Run the server and open `http://127.0.0.1:8000/api/docs/` for interactive Swagger documentation. The OpenAPI schema is available at `http://127.0.0.1:8000/api/schema/`.
The generated schema is also included as `openapi.yaml` for Postman import or submission.

## Concurrency

Booking creation is kept in `appointments/services.py`, not in the view. It wraps the operation in `transaction.atomic()` and locks the appointment slot with `select_for_update()` before it counts active bookings and assigns the next queue number. This serializes booking attempts for the same slot, so capacity cannot be exceeded by simultaneous requests. A database unique constraint also prevents duplicate customer-slot records.
