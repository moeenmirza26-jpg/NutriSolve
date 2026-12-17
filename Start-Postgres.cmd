@echo off
setlocal
set "PGROOT=%~dp0.run\postgres"
if not exist "%PGROOT%\data\PG_VERSION" (
  echo NutriSolve's portable PostgreSQL cluster was not found.
  exit /b 1
)
"%PGROOT%\pgsql\bin\pg_ctl.exe" -D "%PGROOT%\data" status >nul 2>&1
if not errorlevel 1 exit /b 0
"%PGROOT%\pgsql\bin\pg_ctl.exe" -D "%PGROOT%\data" -l "%PGROOT%\postgres.log" -w start
exit /b %errorlevel%
