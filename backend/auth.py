"""NutriSolve Sprint 1: minimal account registration/login and role checks.

Local academic prototype using synthetic accounts. Not a complete production
healthcare authentication system: add login rate limits, email verification,
password reset, refresh/revocation, secure deployment, and security review.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4
import os
import unicodedata

import jwt
import psycopg
from dotenv import dotenv_values
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pwdlib import PasswordHash
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from database import connect
from invites import hash_token
from validation import SafeRoute, SafeStr

router = APIRouter(prefix="/auth", tags=["Authentication"], route_class=SafeRoute)
_passwords = PasswordHash.recommended()
_bearer = HTTPBearer(auto_error=False)
_TOKEN_TTL_MINUTES = 30


PASSWORD_RULE_MESSAGE = "Use at least 8 characters, one uppercase letter and one special character (such as !, @ or #)."


def check_password_rules(value: str) -> str:
    if not any("A" <= c <= "Z" for c in value) or not any(unicodedata.category(c)[0] in "PS" for c in value):
        raise ValueError(PASSWORD_RULE_MESSAGE)
    return value


def hash_password(password: str) -> str:
    return _passwords.hash(password)


class EmailPayload(BaseModel):
    email: EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def lowercase_email(cls, value):
        if isinstance(value, str) and value != value.lower():
            raise ValueError("Use lowercase letters in your email address.")
        return value


class RegisterPayload(EmailPayload):
    model_config = ConfigDict(extra="forbid")
    full_name: SafeStr = Field(min_length=2, max_length=100)
    email: EmailStr
    password: SafeStr = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def password_rules(cls, value):
        return check_password_rules(value)
    # No role property: visitors may only create patient accounts.


class LoginPayload(EmailPayload):
    email: EmailStr
    password: SafeStr


class ChangePasswordPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: SafeStr = Field(min_length=1, max_length=128)
    new_password: SafeStr = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def new_password_rules(cls, value):
        return check_password_rules(value)


class PublicUser(BaseModel):
    id: UUID
    full_name: str
    email: EmailStr
    role: str
    patient_number: int | None = None
    must_change_password: bool = False


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool = False


# While must_change_password is set, only these endpoints work.
PASSWORD_CHANGE_EXEMPT_PATHS = {"/auth/me", "/auth/change-password"}


def _secret() -> str:
    env_file = Path(__file__).with_name(".env")
    key = os.environ.get("NUTRISOLVE_JWT_SECRET") or dotenv_values(env_file).get("NUTRISOLVE_JWT_SECRET")
    if not key or len(key) < 32:
        raise RuntimeError("Configure NUTRISOLVE_JWT_SECRET with >=32 random characters in backend/.env")
    return key


def create_access_token(user_id: UUID, now: datetime | None = None) -> str:
    issued = now or datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": issued,
            "exp": issued + timedelta(minutes=_TOKEN_TTL_MINUTES),
            "iss": "nutrisolve",
            "aud": "nutrisolve-api",
        },
        _secret(),
        algorithm="HS256",
    )


def decode_access_token(token: str) -> UUID:
    claims = jwt.decode(
        token,
        _secret(),
        algorithms=["HS256"],
        issuer="nutrisolve",
        audience="nutrisolve-api",
        options={"require": ["sub", "iat", "exp", "iss", "aud"]},
    )
    return UUID(claims["sub"])


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


def public_user(row: dict) -> dict:
    out = {key: row[key] for key in ("id", "full_name", "email", "role")}
    out["patient_number"] = row.get("patient_number")
    out["must_change_password"] = bool(row.get("must_change_password", False))
    return out


@router.post("/register", response_model=PublicUser, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterPayload):
    # Never accept role, is_active or an ID from the client.
    email = str(payload.email).strip().lower()
    full_name = payload.full_name.strip()
    if len(full_name) < 2:
        raise HTTPException(422, "Full name must contain at least two non-space characters")
    user_id = uuid4()
    password_hash = _passwords.hash(payload.password)
    try:
        with connect() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    """INSERT INTO auth_users (id, full_name, email, password_hash, role, patient_number)
                       VALUES (%s, %s, %s, %s, 'patient', nextval('patient_number_seq'))
                       RETURNING id, full_name, email, role, patient_number, must_change_password""",
                    (user_id, full_name, email, password_hash),
                )
                row = cur.fetchone()
    except UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with that email already exists")
    return public_user(row)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginPayload):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                "SELECT id, password_hash, is_active, must_change_password FROM auth_users WHERE LOWER(email) = %s",
                (str(payload.email).strip().lower(),),
            )
            user = cur.fetchone()
    if user is None or not user["is_active"] or not _passwords.verify(payload.password, user["password_hash"]):
        raise unauthorized()
    return TokenResponse(
        access_token=create_access_token(user["id"]),
        must_change_password=bool(user["must_change_password"]),
    )


def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)):
    if credentials is None:
        raise unauthorized()
    try:
        user_id = decode_access_token(credentials.credentials)
    except (InvalidTokenError, ValueError, TypeError):
        raise unauthorized()
    # Read on every request, so a password change takes effect immediately.
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """SELECT id, full_name, email, role, is_active, patient_number, must_change_password
                   FROM auth_users WHERE id = %s""",
                (user_id,),
            )
            user = cur.fetchone()
    if user is None or not user["is_active"]:
        raise unauthorized()
    if user["must_change_password"] and request.url.path not in PASSWORD_CHANGE_EXEMPT_PATHS:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Password change required before continuing")
    return user


def require_roles(*allowed_roles: str):
    def check(user: dict = Depends(current_user)) -> dict:
        if user["role"] not in allowed_roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted for this account")
        return user
    return check


@router.get("/me", response_model=PublicUser)
def me(user: dict = Depends(current_user)):
    return public_user(user)


@router.get("/dietitian-check")
def dietitian_check(user: dict = Depends(require_roles("dietitian", "admin"))):
    # Demonstrates a protected endpoint; not a clinical-data endpoint.
    return {"status": "authorized", "role": user["role"]}


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(payload: ChangePasswordPayload, user: dict = Depends(current_user)):
    # Every role may change its own password. The first-login flag is cleared here.
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("SELECT password_hash FROM auth_users WHERE id = %s", (user["id"],))
            row = cur.fetchone()
            if row is None or not _passwords.verify(payload.current_password, row["password_hash"]):
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
            if payload.new_password == payload.current_password:
                raise HTTPException(422, "New password must be different from the current one")
            cur.execute(
                "UPDATE auth_users SET password_hash = %s, must_change_password = FALSE WHERE id = %s",
                (_passwords.hash(payload.new_password), user["id"]),
            )
    return None


# KAN-106: sign-in invites. Public, because the patient has no password yet.
INVITE_NOT_VALID = "This link is not valid."
INVITE_USED = "This link was already used."
INVITE_EXPIRED = "This link has expired."


class InviteTokenPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: SafeStr = Field(min_length=1, max_length=200)


class InviteAcceptPayload(InviteTokenPayload):
    new_password: SafeStr = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def new_password_rules(cls, value):
        return check_password_rules(value)


class InviteCheckOut(BaseModel):
    patient_first_name: str
    dietitian_name: str | None


_SELECT_INVITE = """SELECT i.patient_id, i.expires_at, i.accepted_at, u.is_active, u.full_name AS patient_name,
                           (SELECT d.full_name FROM dietitian_patient_assignments a
                            JOIN auth_users d ON d.id=a.dietitian_id
                            WHERE a.patient_id=i.patient_id
                            ORDER BY a.created_at, a.dietitian_id LIMIT 1) AS dietitian_name
                    FROM patient_invites i
                    JOIN auth_users u ON u.id=i.patient_id AND u.role='patient'
                    WHERE i.token_hash=%s"""


def _require_usable_invite(row: dict | None, now: datetime) -> None:
    """Raises for an unknown, replaced, inactive, used or expired invite. Changes nothing."""
    if row is None or not row["is_active"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, INVITE_NOT_VALID)
    if row["accepted_at"] is not None:
        raise HTTPException(status.HTTP_410_GONE, INVITE_USED)
    if row["expires_at"] <= now:
        raise HTTPException(status.HTTP_410_GONE, INVITE_EXPIRED)


@router.post("/invite/check", response_model=InviteCheckOut)
def check_invite(payload: InviteTokenPayload):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_INVITE, (hash_token(payload.token),))
            row = cur.fetchone()
    _require_usable_invite(row, datetime.now(timezone.utc))
    first_name = row["patient_name"].split()[0]
    return InviteCheckOut(patient_first_name=first_name, dietitian_name=row["dietitian_name"])


@router.post("/invite/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_invite(payload: InviteAcceptPayload):
    # The invite row is locked, then checked, so two requests with one link cannot both succeed.
    password_hash = _passwords.hash(payload.new_password)
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_INVITE + " FOR UPDATE OF i", (hash_token(payload.token),))
            row = cur.fetchone()
            _require_usable_invite(row, datetime.now(timezone.utc))
            cur.execute("UPDATE auth_users SET password_hash = %s, must_change_password = FALSE WHERE id = %s",
                        (password_hash, row["patient_id"]))
            cur.execute("UPDATE patient_invites SET accepted_at = NOW(), updated_at = NOW() WHERE patient_id = %s",
                        (row["patient_id"],))
    return None
