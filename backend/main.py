import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from database import connect
from auth import router as auth_router

app = FastAPI(title="NutriSolve API")
app.include_router(auth_router)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def database_health():
    try:
        with connect() as connection:
            connection.execute("SELECT 1")
    except (psycopg.Error, RuntimeError):
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ok"}
