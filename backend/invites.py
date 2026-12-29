"""KAN-106: sign-in invites for dietitian-created patient accounts.

A token is random, lasts 48 hours and works once. Only its SHA-256 hash is stored.
Tokens and links are never logged or returned by the API.
"""
import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

import mailer
from database import connect

logger = logging.getLogger(__name__)

INVITE_TTL = timedelta(hours=48)
InviteStatus = Literal["pending", "accepted", "failed", "expired"]


def new_invite_token() -> tuple[str, str]:
    """Return (token, token_hash). Only the hash is stored."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def invite_expiry(now: datetime | None = None) -> datetime:
    return (now or datetime.now(timezone.utc)) + INVITE_TTL


def invite_status(*, expires_at: datetime | None, sent: bool, accepted_at: datetime | None,
                  now: datetime) -> InviteStatus | None:
    """No invite (expires_at None) gives None. Checked in this order: accepted, failed, expired, pending."""
    if expires_at is None:
        return None
    if accepted_at is not None:
        return "accepted"
    if not sent:
        return "failed"
    if expires_at <= now:
        return "expired"
    return "pending"


def deliver_invite(patient_id: UUID, token: str, to: str, patient_name: str, dietitian_name: str) -> bool:
    """Send the invite email, then mark the invite as sent. Call only after the account transaction has committed.

    Returns False on any failure, including a missing setting or a failed database update. Logs the error type only.
    """
    try:
        link = f"{mailer.app_base_url().rstrip('/')}/invite#token={token}"
        mailer.send_invite_email(to, patient_name, dietitian_name, link)
    except Exception as exc:  # any failure means "not sent"; the account itself is kept
        logger.error("Invite email failed (%s)", type(exc).__name__)
        return False
    # The hash match means an older send cannot mark a newer invite as sent.
    try:
        with connect() as conn:
            conn.execute(
                "UPDATE patient_invites SET sent = TRUE, updated_at = NOW() WHERE patient_id = %s AND token_hash = %s",
                (patient_id, hash_token(token)),
            )
    except Exception as exc:  # the account is already committed, so the request must not fail
        # The stored status stays "failed", so report the same. Resending recovers.
        logger.error("Invite could not be marked as sent (%s)", type(exc).__name__)
        return False
    return True
