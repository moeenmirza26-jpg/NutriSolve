# NutriSolve

Local starter: a Vue frontend checks the FastAPI backend. PostgreSQL is used locally for a synthetic persistence demo. There is no login, AI, or real patient data.

## Start on Windows

From this project folder, open two Command Prompt windows.

Backend:
```cmd
cd backend
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Frontend:
```cmd
cd frontend
npm run dev
```

Open http://127.0.0.1:5173/. The page should say **Backend connected**.
The API health check is http://127.0.0.1:8000/health and the API docs are http://127.0.0.1:8000/docs.
Press Ctrl+C in each terminal to stop the servers.

The Vue page fetches `/api/health`. Vite forwards that request to the backend's `/health` route during local development. This proxy is not a production hosting setup.

## Reinstall dependencies if needed

From `backend`: `py -3.12 -m venv .venv`, then `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
From `frontend`: `npm ci`.

## Verify changes

From `backend`: `.venv\Scripts\python.exe -m unittest -v`.
From `frontend`: `npm run build`.

## Local PostgreSQL (demo only)

On the prepared Windows PC, double-click Start-NutriSolve.cmd to start the project, including the portable PostgreSQL server. For manual startup, run Start-Postgres.cmd first. The portable instance listens only on 127.0.0.1:55432 and is not a Windows service. Its private files are under .run/postgres. Do not delete that folder if you want to keep the demo data.

For a separate installation, create a dedicated local database and a non-superuser role for this app. Copy backend/.env.example to backend/.env and enter that database's connection URL. Do not commit backend/.env or share the password. The regular /health route does not require a database. Open http://127.0.0.1:8000/health/db to check the database connection.

From backend, create a fake profile with:
    .venv\Scripts\python.exe demo_profile.py

It prints its ID. Read it back in a new process using that number, for example:
    .venv\Scripts\python.exe demo_profile.py 1

This is a local database test, not a patient-facing feature. Do not use real patient information.
