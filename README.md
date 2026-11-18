# Summit Trails Trekking Management

A trekking coordination app with separate workspaces for trekkers, field staff, and administrators.

## What it supports

- Trekkers can register, sign in, update their username, email, and password, browse upcoming open treks, search by route, and filter by location, difficulty, and duration. The trek API accepts `q`, `location`, `difficulty`, `min_duration`, and `max_duration` query parameters. They can reserve an available place, review booking statuses and trekking history, and cancel an active booking. Rebooking after cancellation creates a new history record; only one active booking per user and trek is allowed.
- Trek staff accounts created by administrators can sign in to review their assigned trek and participant roster/count, manage remaining slots and booking status, and mark the trek started or completed. Staff cannot self-register or access staff features until provisioned by an administrator. Completing a trek also marks its active bookings complete; completed participants remain visible in the roster.
- Administrators can create, update, and remove treks; create and manage staff accounts; assign staff; view and search all bookings, users, staff, and treks; deactivate or blacklist accounts; and review trekking and booking statistics. The all-bookings view includes booked, cancelled, and completed history.
- Public registration always creates a trekker account. Staff accounts are created by administrators and can log in only after provisioned; trekker, staff, and administrator APIs require a role-specific JWT. The sole initial administrator is created programmatically during database initialization, and public registration cannot create an administrator account.

## Run locally

Install backend dependencies:

```powershell
cd backend
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start Redis before the API and Celery worker. By default, the application uses `redis://localhost:6379/0` for the Celery queue and shared cache; set `TMA_REDIS_URL` to use another Redis URL. Available treks are cached for 60 seconds by default; change this with `TMA_TREK_CACHE_SECONDS`. Trek data is invalidated after changes, and the API falls back to the database if Redis is unavailable.

Start the API in one terminal:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python app.py
```

Configure SMTP with `TMA_SMTP_HOST`, `TMA_SMTP_PORT`, `TMA_EMAIL_FROM`, and optionally `TMA_SMTP_USERNAME`, `TMA_SMTP_PASSWORD`, `TMA_SMTP_USE_SSL`, and `TMA_SMTP_STARTTLS`. Daily reminders default to 9:00 and can be changed with `TMA_REMINDER_HOUR`, `TMA_REMINDER_MINUTE`, and `TMA_TIMEZONE`. The monthly report defaults to 9:00 on the first day of each month; set `TMA_REPORT_HOUR` and `TMA_REPORT_MINUTE` to change it.

Run the Celery worker and scheduler in another terminal from `backend`:

```powershell
.\venv\Scripts\celery.exe -A tasks.celery_app worker --beat --pool=solo --loglevel=INFO
```

The worker and API must use the same database and export directory. Set `TMA_EXPORT_DIR` if they do not share the default `backend/instance/exports` directory.

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local Vite URL printed in the frontend terminal. The initial administrator defaults to `admin` / `admin123`; set `TMA_ADMIN_USERNAME`, `TMA_ADMIN_EMAIL`, and `TMA_ADMIN_PASSWORD` before starting the backend to configure the bootstrap account. Administrators manage routes, staff assignments, account access, and reports from the admin portal; staff then sign in through the staff portal, and trekkers can register and reserve available places. Trekkers can request a CSV export from their booking-history dashboard; the UI polls the async job and enables download when the file is ready. If the task queue or export ownership cache is unavailable, the API generates and returns the CSV directly. Treks with booking history cannot be deleted, preserving existing booking records.

## API tests

Run the backend test suite from the backend directory:

```powershell
.\venv\Scripts\python.exe -m unittest test_app -v
```
