# Summit Trails Trekking Management

A trekking coordination app with separate workspaces for trekkers, field staff, and administrators.

## What it supports

- Trekkers can register, sign in, update their username, email, and password, browse upcoming open treks, search by route, and filter by location, difficulty, and duration. They can reserve an available place, review booking statuses and trekking history, and cancel an active booking.
- Staff accounts provisioned by administrators can review their assigned trek and participant roster, manage remaining slots and booking status, and mark the trek completed. Completing a trek also marks its active bookings complete.
- Administrators can create, update, and remove treks; create and manage staff accounts; assign staff; search users, staff, and treks; deactivate or blacklist accounts; and review trekking and booking statistics.
- Trekker, staff, and administrator APIs require a role-specific JWT. Public registration always creates a trekker account.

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

Open the local Vite URL printed in the frontend terminal. Administrators manage routes, staff assignments, account access, and reports from the admin portal; staff then sign in through the staff portal, and trekkers can register and reserve available places. Treks with booking history cannot be deleted, preserving existing booking records.

## API tests

Run the backend test suite from the backend directory:

```powershell
.\venv\Scripts\python.exe -m unittest test_app -v
```
