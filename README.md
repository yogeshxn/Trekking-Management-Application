# Summit Trails Trekking Management

A trekking coordination app with separate workspaces for trekkers, field staff, and administrators.

## What it supports

- Trekkers can register, sign in, update their username, email, and password, browse upcoming open treks, search by route, and filter by location, difficulty, and duration. They can reserve an available place, review booking statuses and trekking history, and cancel an active booking.
- Staff accounts provisioned by administrators can review their assigned trek and participant roster/count, manage remaining slots and booking status, and mark the trek started or completed. Completing a trek also marks its active bookings complete; completed participants remain visible in the roster.
- Administrators can create, update, and remove treks; create and manage staff accounts; assign staff; view and search all bookings, users, staff, and treks; deactivate or blacklist accounts; and review trekking and booking statistics.
- Trekker, staff, and administrator APIs require a role-specific JWT. Public registration always creates a trekker account; staff accounts are provisioned by administrators, and the sole initial administrator is created programmatically during database initialization.

## Run locally

Start the API in one terminal:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python app.py
```

Start the frontend in another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local Vite URL printed in the frontend terminal. The initial administrator defaults to `admin` / `admin123`; set `TMA_ADMIN_USERNAME`, `TMA_ADMIN_EMAIL`, and `TMA_ADMIN_PASSWORD` before starting the backend to configure the bootstrap account. Administrators manage routes, staff assignments, account access, and reports from the admin portal; staff then sign in through the staff portal, and trekkers can register and reserve available places. Treks with booking history cannot be deleted, preserving existing booking records.

## API tests

Run the backend test suite from the backend directory:

```powershell
.\venv\Scripts\python.exe -m unittest test_app -v
```
