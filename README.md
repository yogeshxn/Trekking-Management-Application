# Summit Trails Trekking Management

A trekking coordination app with separate workspaces for trekkers, field staff, and administrators.

## What it supports

- Trekkers can browse upcoming open treks, search by route or location, filter by difficulty, reserve an available place, review bookings, and cancel an active booking.
- Staff can review their assigned trek and participant roster, then update the trek status. Completing a trek also marks its active bookings complete.
- Administrators can publish treks, create staff login accounts, and assign one staff member to each trek.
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

Open the local Vite URL printed in the frontend terminal. Administrators publish treks and provision staff accounts from the admin portal; staff then sign in through the staff portal, and trekkers can register and reserve available places.

## API tests

Run the backend test suite from the backend directory:

```powershell
.\venv\Scripts\python.exe -m unittest test_app -v
```
