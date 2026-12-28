"""KAN-107: email invite acceptance tests for patient accounts (synthetic data only). Test IDs I01 to I13.

The mail server is mocked: smtplib.SMTP is replaced in every API test and backend/.env is never read,
so no email is sent. Database access is mocked too.
"""
import logging
import os
import smtplib
import sys
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parent))

import auth
import mailer
from invites import INVITE_TTL, hash_token, invite_expiry, invite_status, new_invite_token
from patients import router as patients_router
from test_patient_invites import ACCOUNT_BODY, find_statement, mock_connection, statements_of

SETTINGS = {
    "SMTP_HOST": "smtp.example.test",
    "SMTP_PORT": "587",
    "SMTP_USERNAME": "sender@example.test",
    "SMTP_PASSWORD": "synthetic-smtp-password-123",
    "APP_BASE_URL": "https://app.example.test",
}
PATIENT_EMAIL = ACCOUNT_BODY["email"]
STORED_PATIENT = {"full_name": "Synthetic Patient", "email": PATIENT_EMAIL}


class RecordingHandler(logging.Handler):
    """Keeps every log line, including any traceback text."""

    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(self.format(record))


class MailMockTestCase(unittest.TestCase):

    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, SETTINGS).start()
        self.dotenv = patch("mailer.dotenv_values", return_value={}).start()

        self.smtp_class = patch("mailer.smtplib.SMTP").start()
        self.server = self.smtp_class.return_value.__enter__.return_value

        self.invite_conn, _ = mock_connection()
        patch("invites.connect", return_value=self.invite_conn).start()

        self.log = RecordingHandler()
        root = logging.getLogger()
        old_level = root.level
        root.addHandler(self.log)
        root.setLevel(logging.DEBUG)
        self.addCleanup(root.removeHandler, self.log)
        self.addCleanup(root.setLevel, old_level)

        app = FastAPI()
        app.include_router(auth.router)
        app.include_router(patients_router)
        self.dietitian_id = uuid4()
        app.dependency_overrides[auth.current_user] = lambda: {
            "id": self.dietitian_id, "role": "dietitian", "full_name": "Synthetic Dietitian",
        }
        # A server error shows as status 500, so a test can report it as a result.
        self.client = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def use_patients_db(self, **kwargs):
        connection, cursor = mock_connection(**kwargs)
        self.patients_connect = patch("patients.connect", return_value=connection).start()
        return connection, cursor

    def use_auth_db(self, **kwargs):
        connection, cursor = mock_connection(**kwargs)
        patch("auth.connect", return_value=connection).start()
        return connection, cursor

    def create_account(self, **changes):
        _, cursor = self.use_patients_db(fetchone={"patient_number": 10})
        response = self.client.post("/patients/accounts", json={**ACCOUNT_BODY, **changes})
        return response, cursor

    def resend(self, body=None, invite=None):
        patient = {**STORED_PATIENT, "email": (body or {}).get("email", PATIENT_EMAIL)}
        _, cursor = self.use_patients_db(
            fetchone=[{"x": 1}, {"accepted_at": None, **(invite or {})}, patient])
        response = self.client.post(f"/patients/assigned/{uuid4()}/invite", json=body or {})
        return response, cursor

    def sent_message(self):
        self.server.send_message.assert_called_once()
        return self.server.send_message.call_args.args[0]

    def sent_link(self):
        lines = self.sent_message().get_content().splitlines()
        return next(line for line in lines if "/invite#token=" in line)

    def sent_token(self):
        return self.sent_link().split("#token=", 1)[1]


class EndToEndMailTests(MailMockTestCase):

    def test_i01_account_creation_sends_one_correct_email(self):
        response, _ = self.create_account(allergens=["peanuts"], allergies="",
                                          conditions=["type_2_diabetes"], medical_conditions="")

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["invite_status"], "pending")
        message = self.sent_message()
        self.assertEqual(message["To"], PATIENT_EMAIL)
        self.assertEqual(parseaddr(message["From"]), ("NutriSolve", "sender@example.test"))
        self.assertEqual(message["Subject"], "Your NutriSolve account")
        self.assertIsNone(message["Cc"])
        self.assertIsNone(message["Bcc"])
        self.assertRegex(self.sent_link(), r"^https://app\.example\.test/invite#token=[A-Za-z0-9_-]{43}$")
        content = message.get_content().lower()
        for health_word in ("peanut", "diabetes", "allerg", "condition", "1990", "175", "70 kg"):
            self.assertNotIn(health_word, content.replace(self.sent_token().lower(), ""))

    def test_i01_trailing_slash_in_the_base_url_gives_no_double_slash(self):
        os.environ["APP_BASE_URL"] = "https://app.example.test/"
        self.create_account()
        self.assertTrue(self.sent_link().startswith("https://app.example.test/invite#token="))

    def test_i02_the_emailed_token_works_on_check_and_accept(self):
        _, cursor = self.create_account()
        _, insert_params = find_statement(cursor, "INSERT INTO patient_invites").args
        token = self.sent_token()
        row = {"patient_id": insert_params[0], "expires_at": insert_params[2], "accepted_at": None,
               "is_active": True, "patient_name": "Synthetic Patient", "dietitian_name": "Synthetic Dietitian"}
        _, auth_cursor = self.use_auth_db(fetchone=row)

        check = self.client.post("/auth/invite/check", json={"token": token})
        accept = self.client.post("/auth/invite/accept", json={"token": token, "new_password": "NewSecret!9"})

        self.assertEqual(check.status_code, 200, check.text)
        self.assertEqual(accept.status_code, 204, accept.text)
        looked_up = [c.args[1][0] for c in auth_cursor.execute.call_args_list
                     if "WHERE i.token_hash" in c.args[0]]
        self.assertEqual(looked_up, [insert_params[1], insert_params[1]])


class SendFailureTests(MailMockTestCase):

    def assert_failed_and_kept(self, response, cursor):
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.invite_conn.execute.assert_not_called()
        self.assertFalse(any("DELETE" in s for s in statements_of(cursor)))

    def test_i03_connection_failures_report_failed_and_keep_the_account(self):
        for error in (ConnectionRefusedError(), TimeoutError(), smtplib.SMTPConnectError(421, b"busy")):
            with self.subTest(error=type(error).__name__):
                self.smtp_class.side_effect = error
                self.assert_failed_and_kept(*self.create_account())

    def test_i03_starttls_failure_stops_before_login_and_send(self):
        for error in (smtplib.SMTPNotSupportedError(), OSError("certificate problem")):
            with self.subTest(error=type(error).__name__):
                self.server.reset_mock()
                self.server.starttls.side_effect = error
                self.assert_failed_and_kept(*self.create_account())
                self.server.login.assert_not_called()
                self.server.send_message.assert_not_called()

    def test_i03_rejected_login_or_recipient_reports_failed(self):
        errors = {
            "login": smtplib.SMTPAuthenticationError(535, b"bad credentials"),
            "send_message": smtplib.SMTPRecipientsRefused({PATIENT_EMAIL: (550, b"no such user")}),
        }
        for step, error in errors.items():
            with self.subTest(step=step):
                self.server.reset_mock(side_effect=True)
                getattr(self.server, step).side_effect = error
                self.assert_failed_and_kept(*self.create_account())

    def test_i04_each_missing_setting_reports_failed_without_connecting(self):
        for name in SETTINGS:
            with self.subTest(setting=name), patch.dict(os.environ):
                del os.environ[name]
                self.log.lines.clear()
                self.assert_failed_and_kept(*self.create_account())
                self.smtp_class.assert_not_called()
                with self.assertRaises(mailer.MailError) as caught:
                    mailer.send_invite_email(PATIENT_EMAIL, "Synthetic", "Synthetic", "link") \
                        if name != "APP_BASE_URL" else mailer.app_base_url()
                self.assertIn(name, str(caught.exception))

    def test_i04_a_port_that_is_not_a_number_reports_failed(self):
        os.environ["SMTP_PORT"] = "five-eight-seven"
        self.assert_failed_and_kept(*self.create_account())
        self.smtp_class.assert_not_called()

    def test_i05_environment_wins_over_the_env_file(self):
        self.dotenv.return_value = {"SMTP_HOST": "file.example.test"}
        self.create_account()
        self.assertEqual(self.smtp_class.call_args.args, ("smtp.example.test", 587))

    def test_i05_env_file_is_used_when_the_environment_is_empty(self):
        for name in SETTINGS:
            del os.environ[name]
        self.dotenv.return_value = {**SETTINGS, "SMTP_HOST": "file.example.test"}
        response, _ = self.create_account()
        self.assertEqual(response.json()["invite_status"], "pending")
        self.assertEqual(self.smtp_class.call_args.args, ("file.example.test", 587))


class LogSafetyTests(MailMockTestCase):

    def assert_no_secrets_logged(self, token):
        logged = "\n".join(self.log.lines)
        for secret in (token, hash_token(token), "/invite#token=",
                       SETTINGS["SMTP_PASSWORD"], PATIENT_EMAIL):
            self.assertNotIn(secret, logged)

    def test_i06_nothing_secret_is_logged_when_the_send_works(self):
        response, _ = self.create_account()
        self.assertEqual(response.json()["invite_status"], "pending")
        self.assert_no_secrets_logged(self.sent_token())

    def test_i06_nothing_secret_is_logged_when_the_send_fails(self):
        seen = []

        def fail_and_quote_everything(message):
            seen.append(message.get_content())
            raise smtplib.SMTPDataError(
                554, f"{message.get_content()} {PATIENT_EMAIL} {SETTINGS['SMTP_PASSWORD']}".encode())

        self.server.send_message.side_effect = fail_and_quote_everything
        response, _ = self.create_account()

        self.assertEqual(response.json()["invite_status"], "failed")
        token = seen[0].split("#token=", 1)[1].split()[0]
        self.assertTrue(any("SMTPDataError" in line for line in self.log.lines))
        self.assert_no_secrets_logged(token)
        self.assertNotIn(token, response.text)

    def test_i07_account_is_reported_when_marking_as_sent_fails(self):
        self.invite_conn.execute.side_effect = psycopg.OperationalError("database went away")

        response, _ = self.create_account()

        self.server.send_message.assert_called_once()  # the email has already gone out
        self.assertEqual(response.status_code, 201,
                         "the account exists and the email was sent, but the request failed")

    def test_i07_resend_is_reported_when_marking_as_sent_fails(self):
        self.invite_conn.execute.side_effect = psycopg.OperationalError("database went away")

        response, _ = self.resend()

        self.server.send_message.assert_called_once()
        self.assertEqual(response.status_code, 200,
                         "the email was sent, but the request failed")


class LifetimeAndTokenTests(MailMockTestCase):

    def test_i08_invite_lasts_48_hours(self):
        now = datetime.now(timezone.utc)
        self.assertEqual(INVITE_TTL, timedelta(hours=48))
        self.assertEqual(invite_expiry(now), now + timedelta(hours=48))

        _, cursor = self.create_account()
        _, params = find_statement(cursor, "INSERT INTO patient_invites").args
        self.assertGreaterEqual(params[2], now + timedelta(hours=48))
        self.assertLessEqual(params[2], datetime.now(timezone.utc) + timedelta(hours=48))

    def test_i08_invite_is_expired_at_the_exact_expiry_moment(self):
        now = datetime.now(timezone.utc)
        self.assertEqual(invite_status(expires_at=now, sent=True, accepted_at=None, now=now), "expired")
        with self.assertRaises(HTTPException) as caught:
            auth._require_usable_invite({"is_active": True, "accepted_at": None, "expires_at": now}, now)
        self.assertEqual(caught.exception.status_code, 410)

    def test_i08_tokens_are_unique_and_long(self):
        pairs = [new_invite_token() for _ in range(1000)]
        self.assertEqual(len({token for token, _ in pairs}), 1000)
        self.assertTrue(all(len(token) >= 43 and hash_token(token) == digest for token, digest in pairs))


class ResendTests(MailMockTestCase):

    def test_i09_expired_or_failed_invite_is_renewed(self):
        past = datetime.now(timezone.utc) - timedelta(days=3)
        for label, invite in (("expired", {"expires_at": past, "sent": True}),
                              ("failed", {"expires_at": past, "sent": False})):
            with self.subTest(invite=label):
                self.server.reset_mock()
                before = datetime.now(timezone.utc)
                response, cursor = self.resend(invite=invite)

                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["invite_status"], "pending")
                _, params = find_statement(cursor, "UPDATE patient_invites SET token_hash").args
                self.assertEqual(params[0], hash_token(self.sent_token()))
                self.assertGreaterEqual(params[1], before + timedelta(hours=48))

    def test_i10_corrected_email_is_kept_when_the_send_fails(self):
        self.smtp_class.side_effect = ConnectionRefusedError()

        response, cursor = self.resend(body={"email": "corrected.patient@example.com"})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.assertEqual(response.json()["email"], "corrected.patient@example.com")
        self.assertIsNotNone(find_statement(cursor, "UPDATE auth_users SET email"))

    def test_i11_invalid_email_or_unknown_field_is_422(self):
        for body in ({"email": "not-an-email"}, {"email": "a@example.test\r\nBcc: b@example.test"},
                     {"password": "NewSecret!9"}, {"email": PATIENT_EMAIL, "patient_id": str(uuid4())}):
            with self.subTest(body=body):
                self.use_patients_db()
                response = self.client.post(f"/patients/assigned/{uuid4()}/invite", json=body)
                self.assertEqual(response.status_code, 422, response.text)
                self.patients_connect.assert_not_called()
        self.smtp_class.assert_not_called()


class UnusualCharacterTests(MailMockTestCase):

    def post_raw(self, path, body):
        """Sends JSON text as written, so escapes such as \\ud800 reach the server."""
        return self.client.post(path, content=body, headers={"Content-Type": "application/json"})

    def assert_client_error(self, response):
        self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")

    def test_i12_unusual_token_on_check_and_accept_is_a_client_error(self):
        self.use_auth_db(fetchone=None)
        for label, token in (("lone surrogate", r"\ud800"), ("NUL", r"abc\u0000def")):
            with self.subTest(route="check", token=label):
                self.assert_client_error(self.post_raw("/auth/invite/check", f'{{"token":"{token}"}}'))
            with self.subTest(route="accept", token=label):
                self.assert_client_error(self.post_raw(
                    "/auth/invite/accept", f'{{"token":"{token}","new_password":"NewSecret!9"}}'))

    def test_i12_lone_surrogate_in_the_new_password_is_a_client_error(self):
        self.use_auth_db(fetchone=None)
        self.assert_client_error(self.post_raw(
            "/auth/invite/accept", r'{"token":"abc","new_password":"NewSecret!9\ud800"}'))

    def test_i12_lone_surrogate_in_the_patient_name_is_refused_before_the_database(self):
        self.use_patients_db(fetchone={"patient_number": 10})
        fields = ",".join(f'"{key}":"{value}"' if isinstance(value, str) else f'"{key}":{value}'
                          for key, value in ACCOUNT_BODY.items() if key != "full_name")

        response = self.post_raw("/patients/accounts", r'{"full_name":"Synthetic \ud800",' + fields + "}")

        self.assert_client_error(response)
        self.patients_connect.assert_not_called()

    def test_i13_line_breaks_in_the_name_add_no_header_or_recipient(self):
        response, _ = self.create_account(full_name="Synthetic\r\nBcc: other@example.test")

        self.assertEqual(response.status_code, 201, response.text)
        message = self.sent_message()
        self.assertEqual(message.get_all("To"), [PATIENT_EMAIL])
        self.assertIsNone(message["Bcc"])
        self.assertEqual(message["Subject"], "Your NutriSolve account")


if __name__ == "__main__":
    unittest.main()
