import os
from pathlib import Path

import psycopg
from dotenv import dotenv_values


def connect():
    """Open a connection without logging or returning database credentials."""
    env_file = Path(__file__).with_name(".env")
    url = os.environ.get("DATABASE_URL") or dotenv_values(env_file).get("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL in backend/.env")
    return psycopg.connect(url, connect_timeout=3)
