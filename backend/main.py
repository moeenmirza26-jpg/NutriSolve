import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from database import connect
from auth import router as auth_router
from patients import router as patients_router
from nutrition import router as nutrition_router
from recipes import router as recipes_router

app = FastAPI(title="NutriSolve API")
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(nutrition_router)
app.include_router(recipes_router)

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
