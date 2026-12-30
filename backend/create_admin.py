r"""Create a NutriSolve admin account. Admins manage recipes and can read them.

Run from the NutriSolve project root:
    .\backend\.venv\Scripts\python.exe .\backend\create_admin.py

Uses the same DATABASE_URL configuration as the backend. The password is typed at a prompt.
Never run against a database without authorization.
"""

from __future__ import annotations

from getpass import getpass
from uuid import uuid4
import re
import unicodedata

from psycopg.errors import UniqueViolation
from pwdlib import PasswordHash
from database import connect
from mailer import MailError, app_base_url


def main() -> None:
    print("\nNutriSolve | Create an Admin Account")
    print("This will INSERT one admin account into the database configured by backend/.env.")
    print("Existing accounts will not be changed.\n")

    name = input("Admin full name: ").strip()
    if not 2 <= len(name) <= 100:
        raise SystemExit("Full name must contain 2–100 characters.")

    email = input("Admin email: ").strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
        raise SystemExit("Enter a valid email address.")

    password = getpass("New password (8+ characters, one uppercase letter, one special character): ")
    if not 8 <= len(password) <= 128:
        raise SystemExit("Password must contain 8–128 characters.")
    if not any("A" <= c <= "Z" for c in password) or not any(unicodedata.category(c)[0] in "PS" for c in password):
        raise SystemExit("Password needs at least one uppercase letter and one special character (such as !, @ or #).")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")

    print(f"\nCreate admin '{name}' with email '{email}'?")
    if input("Type CREATE to confirm: ").strip() != "CREATE":
        raise SystemExit("Cancelled. No data changed.")

    password_hash = PasswordHash.recommended().hash(password)
    try:
        with connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO auth_users (id, full_name, email, password_hash, role)
                       VALUES (%s, %s, %s, %s, 'admin')""",
                    (uuid4(), name, email, password_hash),
                )
    except UniqueViolation:
        raise SystemExit("An account with that email already exists. No account changed.")

    # The account is already saved, so a missing setting must not look like a failure.
    try:
        where = f"Sign in at {app_base_url()}"
    except MailError:
        where = "Sign in on your NutriSolve web app (set APP_BASE_URL to show its address here)."
    print(f"\nSUCCESS: Admin account created. {where}")


if __name__ == "__main__":
    main()
