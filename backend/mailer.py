"""KAN-106: email sending for patient sign-in invites.

Settings come from the environment first, then from backend/.env, the same way database.py reads DATABASE_URL.
A missing setting raises MailError that names the setting, never its value.
Errors are logged by type only. Passwords, links and recipient addresses are never logged or put in error text.
"""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from dotenv import dotenv_values

logger = logging.getLogger(__name__)

REQUIRED_SETTINGS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USERNAME", "SMTP_PASSWORD", "APP_BASE_URL")
SMTP_TIMEOUT_SECONDS = 10
INVITE_HOURS = 48


class MailError(Exception):
    """Any mail problem. The message names a setting or an error type, never a secret."""


def _setting(name: str, file_values: dict) -> str:
    value = os.environ.get(name) or file_values.get(name)
    if not value:
        raise MailError(f"Set {name} in the environment or in backend/.env")
    return value


def _load_settings() -> dict:
    file_values = dotenv_values(Path(__file__).with_name(".env"))
    settings = {name: _setting(name, file_values) for name in REQUIRED_SETTINGS}
    try:
        settings["SMTP_PORT"] = int(settings["SMTP_PORT"])
    except ValueError:
        raise MailError("SMTP_PORT must be a whole number") from None
    return settings


def app_base_url() -> str:
    """Address of the web app, used to build invite links. Raises MailError if the setting is missing."""
    return _setting("APP_BASE_URL", dotenv_values(Path(__file__).with_name(".env")))


def send_email(to: str, subject: str, body: str) -> None:
    """Send one plain text email over STARTTLS. Raises MailError on any failure."""
    settings = _load_settings()
    sender = settings["SMTP_USERNAME"]
    try:
        message = EmailMessage()
        message["From"] = formataddr(("NutriSolve", sender))
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        with smtplib.SMTP(settings["SMTP_HOST"], settings["SMTP_PORT"], timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.starttls(context=ssl.create_default_context())
            server.login(sender, settings["SMTP_PASSWORD"])
            server.send_message(message)
    except (smtplib.SMTPException, OSError, ValueError) as exc:
        error_type = type(exc).__name__
        logger.error("Email send failed (%s)", error_type)
        raise MailError(f"Email could not be sent ({error_type})") from None


def send_invite_email(to: str, patient_name: str, dietitian_name: str, link: str) -> None:
    """Tell a new patient who created their account and give the one-time sign-in link."""
    body = (
        f"Hello {patient_name},\n\n"
        f"{dietitian_name} has created a NutriSolve account for you.\n"
        "Open this link to set up your account:\n\n"
        f"{link}\n\n"
        f"The link works once and lasts {INVITE_HOURS} hours.\n\n"
        "If you were not expecting this email, you can ignore it.\n"
    )
    send_email(to, "Your NutriSolve account", body)
