@echo off
if not exist "%~dp0backend\.venv\Scripts\python.exe" (
  echo The backend virtual environment is missing. See README.md for setup.
  pause
  exit /b 1
)
if not exist "%~dp0frontend\node_modules\vite\bin\vite.js" (
  echo The frontend dependencies are missing. See README.md for setup.
  pause
  exit /b 1
)
if exist "%~dp0.run\postgres\data\PG_VERSION" (
  call "%~dp0Start-Postgres.cmd"
  if errorlevel 1 (
    echo PostgreSQL did not start. See README.md.
    pause
    exit /b 1
  )
)
start "NutriSolve API" /D "%~dp0backend" cmd.exe /k ".venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"
start "NutriSolve UI" /D "%~dp0frontend" cmd.exe /k "npm.cmd run dev"
echo Open http://127.0.0.1:5173/ once the two servers have started.
