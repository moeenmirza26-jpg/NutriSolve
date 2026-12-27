"""KAN-106: sign-in invite API (synthetic accounts only). Database, email and SMTP are mocked."""

import hashlib
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import auth
from auth import INVITE_EXPIRED, INVITE_NOT_VALID, INVITE_USED
from invites import invite_status
from mailer import MailError
from patients import router as patients_router

SECRET = "synthetic-test-secret-only-1234567890"
BASE_URL = "https://app.example.test"
NOW = datetime.now(timezone.utc)

ACCOUNT_BODY = {
    "full_name": "Synthetic Patient",
    "email": "synthetic.patient@example.com",
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "general_health",
    "allergies": "None",
    "medical_conditions": "None",
}


def mock_connection(fetchone=None, fetchall=None, execute_side_effect=None):
    connection = MagicMock()
    cursor = MagicMock()
    cursor.fetchone.side_effect = fetchone if isinstance(fetchone, list) else None
    if not isinstance(fetchone, list):
        cursor.fetchone.return_value = fetchone
    cursor.fetchall.return_value = fetchall
    cursor.execute.side_effect = execute_side_effect
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    return connection, cursor


def statements_of(cursor):
    return [c.args[0] for c in cursor.execute.call_args_list]


def find_statement(cursor, fragment):
    matches = [c for c in cursor.execute.call_args_list if fragment in c.args[0]]
    return matches[0] if matches else None


class InviteStatusTests(unittest.TestCase):

    def test_no_invite_gives_none(self):
        self.assertIsNone(invite_status(expires_at=None, sent=False, accepted_at=None, now=NOW))

    def test_order_is_accepted_then_failed_then_expired_then_pending(self):
        future = NOW + timedelta(hours=1)
        past = NOW - timedelta(hours=1)
        self.assertEqual(invite_status(expires_at=past, sent=False, accepted_at=NOW, now=NOW), "accepted")
        self.assertEqual(invite_status(expires_at=past, sent=False, accepted_at=None, now=NOW), "failed")
        self.assertEqual(invite_status(expires_at=past, sent=True, accepted_at=None, now=NOW), "expired")
        self.assertEqual(invite_status(expires_at=future, sent=True, accepted_at=None, now=NOW), "pending")


class InviteTestCase(unittest.TestCase):

    def setUp(self):
        # Every patch started below is stopped by patch.stopall at cleanup.
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": SECRET, "APP_BASE_URL": BASE_URL}).start()
        # Ignore any real backend/.env so only the settings set here apply.
        patch("mailer.dotenv_values", return_value={}).start()

        self.send = patch("mailer.send_invite_email").start()
        self.invite_conn, self.invite_cursor = mock_connection()
        patch("invites.connect", return_value=self.invite_conn).start()

        self.app = FastAPI()
        self.app.include_router(auth.router)
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)
        self.addCleanup(self.app.dependency_overrides.clear)

        self.dietitian_id = uuid4()

    def as_role(self, role):
        self.app.dependency_overrides[auth.current_user] = lambda: {
            "id": self.dietitian_id, "role": role, "full_name": "Synthetic Dietitian",
        }

    def use_patients_db(self, **kwargs):
        connection, cursor = mock_connection(**kwargs)
        patch("patients.connect", return_value=connection).start()
        return connection, cursor

    def use_auth_db(self, **kwargs):
        connection, cursor = mock_connection(**kwargs)
        patch("auth.connect", return_value=connection).start()
        return connection, cursor

    def token_from_send(self):
        link = self.send.call_args.args[3]
        return link.split("#token=", 1)[1]


class CreateAccountInviteTests(InviteTestCase):

    def setUp(self):
        super().setUp()
        self.as_role("dietitian")

    def test_account_is_created_with_pending_invite_and_email_sent_after_commit(self):
        events = []
        connection, cursor = self.use_patients_db(fetchone={"patient_number": 10})
        connection.__exit__.side_effect = lambda *args: events.append("commit")
        self.send.side_effect = lambda *args: events.append("send")
        self.invite_conn.execute.side_effect = lambda *args, **kwargs: events.append("mark_sent")

        response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["invite_status"], "pending")
        self.assertEqual(events, ["commit", "send", "mark_sent"])

    def test_no_password_or_token_or_link_is_returned(self):
        _, cursor = self.use_patients_db(fetchone={"patient_number": 10})
        response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        body = response.json()
        self.assertNotIn("temporary_password", body)
        self.assertNotIn("#token=", response.text)
        self.assertNotIn(self.token_from_send(), response.text)
        _, insert_params = find_statement(cursor, "INSERT INTO patient_invites").args
        self.assertNotIn(insert_params[1], response.text)  # the stored hash

    def test_stored_hash_matches_the_token_in_the_link(self):
        _, cursor = self.use_patients_db(fetchone={"patient_number": 10})
        self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        _, insert_params = find_statement(cursor, "INSERT INTO patient_invites").args
        stored_hash = insert_params[1]
        self.assertEqual(hashlib.sha256(self.token_from_send().encode()).hexdigest(), stored_hash)
        self.assertRegex(stored_hash, r"^[0-9a-f]{64}$")
        self.assertEqual(self.send.call_args.args[3],
                         f"{BASE_URL}/invite#token={self.token_from_send()}")

    def test_account_is_created_with_unknown_password_and_no_forced_change(self):
        _, cursor = self.use_patients_db(fetchone={"patient_number": 10})
        self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        insert = find_statement(cursor, "INSERT INTO auth_users").args[0]
        self.assertIn("'patient',nextval('patient_number_seq'),FALSE)", insert)

    def test_failed_email_keeps_the_account_and_reports_failed(self):
        self.send.side_effect = MailError("Email could not be sent (SMTPException)")
        _, cursor = self.use_patients_db(fetchone={"patient_number": 10})

        response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.invite_conn.execute.assert_not_called()  # sent stays FALSE
        statements = statements_of(cursor)
        self.assertTrue(any("INSERT INTO auth_users" in s for s in statements))
        self.assertFalse(any("DELETE" in s for s in statements))

    def test_missing_setting_is_reported_as_failed_not_an_error(self):
        del os.environ["APP_BASE_URL"]
        self.use_patients_db(fetchone={"patient_number": 10})

        response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.send.assert_not_called()

    def test_duplicate_email_returns_409_and_no_invite_is_kept(self):
        def fail_on_account_insert(sql, params=None):
            if "INSERT INTO auth_users" in sql:
                raise UniqueViolation("duplicate")

        _, cursor = self.use_patients_db(execute_side_effect=fail_on_account_insert)
        response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        self.assertEqual(response.status_code, 409)
        self.assertFalse(any("patient_invites" in s for s in statements_of(cursor)))
        self.send.assert_not_called()

    def test_patient_and_admin_cannot_create_accounts(self):
        for role in ("patient", "admin"):
            with self.subTest(role=role):
                self.as_role(role)
                with patch("patients.connect") as connect:
                    response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)
                self.assertEqual(response.status_code, 403)
                connect.assert_not_called()


class ResendInviteTests(InviteTestCase):

    def setUp(self):
        super().setUp()
        self.as_role("dietitian")
        self.patient_id = uuid4()
        self.url = f"/patients/assigned/{self.patient_id}/invite"
        self.patient_row = {"full_name": "Synthetic Patient", "email": "synthetic.patient@example.com"}

    def invite_row(self, **overrides):
        return {"accepted_at": None, **overrides}

    def test_unassigned_dietitian_gets_404_and_nothing_changes(self):
        _, cursor = self.use_patients_db(fetchone=None)
        response = self.client.post(self.url, json={})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(any(st.lstrip().startswith("UPDATE") for st in statements_of(cursor)))

    def test_no_invite_gives_409(self):
        self.use_patients_db(fetchone=[{"x": 1}, None])
        self.assertEqual(self.client.post(self.url, json={}).status_code, 409)

    def test_resend_after_acceptance_is_refused_and_password_is_untouched(self):
        _, cursor = self.use_patients_db(fetchone=[{"x": 1}, self.invite_row(accepted_at=NOW)])
        response = self.client.post(self.url, json={})
        self.assertEqual(response.status_code, 409)
        self.assertFalse(any(st.lstrip().startswith("UPDATE") for st in statements_of(cursor)))
        self.send.assert_not_called()

    def test_resend_replaces_the_token_and_sends_again(self):
        _, cursor = self.use_patients_db(fetchone=[{"x": 1}, self.invite_row(), self.patient_row])

        response = self.client.post(self.url, json={})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["invite_status"], "pending")
        self.assertEqual(response.json()["email"], self.patient_row["email"])
        update = find_statement(cursor, "UPDATE patient_invites SET token_hash").args
        self.assertIn("sent=FALSE", update[0])
        new_hash = update[1][0]
        self.assertEqual(hashlib.sha256(self.token_from_send().encode()).hexdigest(), new_hash)
        self.assertEqual(self.invite_conn.execute.call_args.args[1][1], new_hash)  # sent=TRUE matches this hash

    def test_corrected_email_is_saved_and_used_for_the_send(self):
        _, cursor = self.use_patients_db(fetchone=[
            {"x": 1}, self.invite_row(),
            {"full_name": "Synthetic Patient", "email": "corrected.patient@example.com"},
        ])

        response = self.client.post(self.url, json={"email": "corrected.patient@example.com"})

        self.assertEqual(response.status_code, 200)
        update = find_statement(cursor, "UPDATE auth_users SET email").args
        self.assertEqual(update[1], ("corrected.patient@example.com", self.patient_id))
        self.assertEqual(self.send.call_args.args[0], "corrected.patient@example.com")

    def test_taken_email_gives_409_and_the_invite_is_not_replaced(self):
        def fail_on_email_update(sql, params=None):
            if "UPDATE auth_users SET email" in sql:
                raise UniqueViolation("duplicate")

        _, cursor = self.use_patients_db(
            fetchone=[{"x": 1}, self.invite_row()], execute_side_effect=fail_on_email_update)

        response = self.client.post(self.url, json={"email": "taken@example.com"})

        self.assertEqual(response.status_code, 409)
        self.assertFalse(any("UPDATE patient_invites" in s for s in statements_of(cursor)))
        self.send.assert_not_called()

    def test_failed_email_keeps_the_account_and_reports_failed(self):
        self.send.side_effect = MailError("Email could not be sent (SMTPException)")
        _, cursor = self.use_patients_db(fetchone=[{"x": 1}, self.invite_row(), self.patient_row])

        response = self.client.post(self.url, json={})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.invite_conn.execute.assert_not_called()
        self.assertFalse(any("DELETE" in s for s in statements_of(cursor)))

    def test_uppercase_email_is_rejected_before_any_database_access(self):
        with patch("patients.connect") as connect:
            response = self.client.post(self.url, json={"email": "Patient@Example.com"})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_patient_and_admin_are_refused(self):
        for role in ("patient", "admin"):
            with self.subTest(role=role):
                self.as_role(role)
                with patch("patients.connect") as connect:
                    response = self.client.post(self.url, json={})
                self.assertEqual(response.status_code, 403)
                connect.assert_not_called()


class InviteLinkTests(InviteTestCase):

    def invite_row(self, **overrides):
        row = {
            "patient_id": uuid4(), "expires_at": NOW + timedelta(hours=1), "accepted_at": None,
            "is_active": True, "patient_name": "Synthetic Patient", "dietitian_name": "Synthetic Dietitian",
        }
        row.update(overrides)
        return row

    def test_valid_link_is_checked_and_nothing_is_changed(self):
        _, cursor = self.use_auth_db(fetchone=self.invite_row())

        response = self.client.post("/auth/invite/check", json={"token": "valid-token"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"patient_first_name": "Synthetic", "dietitian_name": "Synthetic Dietitian"})
        self.assertFalse(any(word in s for s in statements_of(cursor) for word in ("UPDATE", "INSERT", "DELETE")))

    def test_unknown_or_replaced_link_gives_404_for_check_and_accept(self):
        self.use_auth_db(fetchone=None)
        check = self.client.post("/auth/invite/check", json={"token": "replaced-token"})
        self.assertEqual((check.status_code, check.json()["detail"]), (404, INVITE_NOT_VALID))

        self.use_auth_db(fetchone=None)
        accept = self.client.post("/auth/invite/accept", json={"token": "replaced-token", "new_password": "NewSecret!9"})
        self.assertEqual((accept.status_code, accept.json()["detail"]), (404, INVITE_NOT_VALID))

    def test_inactive_account_gives_404(self):
        self.use_auth_db(fetchone=self.invite_row(is_active=False))
        response = self.client.post("/auth/invite/check", json={"token": "valid-token"})
        self.assertEqual((response.status_code, response.json()["detail"]), (404, INVITE_NOT_VALID))

    def test_used_link_gives_410_for_check_and_accept(self):
        self.use_auth_db(fetchone=self.invite_row(accepted_at=NOW))
        check = self.client.post("/auth/invite/check", json={"token": "used-token"})
        self.assertEqual((check.status_code, check.json()["detail"]), (410, INVITE_USED))

        _, cursor = self.use_auth_db(fetchone=self.invite_row(accepted_at=NOW))
        accept = self.client.post("/auth/invite/accept", json={"token": "used-token", "new_password": "NewSecret!9"})
        self.assertEqual((accept.status_code, accept.json()["detail"]), (410, INVITE_USED))
        self.assertFalse(any(st.lstrip().startswith("UPDATE") for st in statements_of(cursor)))

    def test_expired_link_gives_410_and_changes_nothing(self):
        self.use_auth_db(fetchone=self.invite_row(expires_at=NOW - timedelta(minutes=1)))
        check = self.client.post("/auth/invite/check", json={"token": "expired-token"})
        self.assertEqual((check.status_code, check.json()["detail"]), (410, INVITE_EXPIRED))

        _, cursor = self.use_auth_db(fetchone=self.invite_row(expires_at=NOW - timedelta(minutes=1)))
        accept = self.client.post("/auth/invite/accept", json={"token": "expired-token", "new_password": "NewSecret!9"})
        self.assertEqual((accept.status_code, accept.json()["detail"]), (410, INVITE_EXPIRED))
        self.assertFalse(any(st.lstrip().startswith("UPDATE") for st in statements_of(cursor)))

    def test_accept_sets_the_password_and_marks_the_invite_used(self):
        row = self.invite_row()
        _, cursor = self.use_auth_db(fetchone=row)

        response = self.client.post("/auth/invite/accept", json={"token": "valid-token", "new_password": "NewSecret!9"})

        self.assertEqual(response.status_code, 204)
        password_update = find_statement(cursor, "UPDATE auth_users SET password_hash").args
        self.assertIn("must_change_password = FALSE", password_update[0])
        self.assertTrue(auth._passwords.verify("NewSecret!9", password_update[1][0]))
        self.assertEqual(password_update[1][1], row["patient_id"])
        self.assertIsNotNone(find_statement(cursor, "UPDATE patient_invites SET accepted_at"))

    def test_second_use_of_the_same_link_is_refused(self):
        unused = self.invite_row()
        used = {**unused, "accepted_at": NOW}
        self.use_auth_db(fetchone=[unused, used])

        first = self.client.post("/auth/invite/accept", json={"token": "one-link", "new_password": "NewSecret!9"})
        second = self.client.post("/auth/invite/accept", json={"token": "one-link", "new_password": "OtherSecret!9"})

        self.assertEqual(first.status_code, 204)
        self.assertEqual((second.status_code, second.json()["detail"]), (410, INVITE_USED))

    def test_weak_password_is_refused_and_the_invite_stays_unused(self):
        with patch("auth.connect") as connect:
            response = self.client.post("/auth/invite/accept", json={"token": "valid-token", "new_password": "weakpass"})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_password_shorter_than_eight_characters_is_refused(self):
        with patch("auth.connect") as connect:
            response = self.client.post("/auth/invite/accept", json={"token": "valid-token", "new_password": "Ab!1"})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_token_longer_than_200_characters_is_refused(self):
        with patch("auth.connect") as connect:
            response = self.client.post("/auth/invite/check", json={"token": "x" * 201})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()


class RosterInviteStatusTests(InviteTestCase):

    def test_roster_returns_email_and_invite_status_for_each_patient(self):
        self.as_role("dietitian")
        now = datetime.now(timezone.utc)
        rows = [
            {"patient_id": uuid4(), "full_name": "No Invite", "email": "a@example.test", "patient_number": 1,
             "has_profile": False, "sent": None, "accepted_at": None, "expires_at": None},
            {"patient_id": uuid4(), "full_name": "Pending", "email": "b@example.test", "patient_number": 2,
             "has_profile": True, "sent": True, "accepted_at": None, "expires_at": now + timedelta(hours=5)},
            {"patient_id": uuid4(), "full_name": "Failed", "email": "c@example.test", "patient_number": 3,
             "has_profile": True, "sent": False, "accepted_at": None, "expires_at": now + timedelta(hours=5)},
            {"patient_id": uuid4(), "full_name": "Accepted", "email": "d@example.test", "patient_number": 4,
             "has_profile": True, "sent": True, "accepted_at": now, "expires_at": now + timedelta(hours=5)},
        ]
        self.use_patients_db(fetchall=rows)

        response = self.client.get("/patients/roster")

        self.assertEqual(response.status_code, 200)
        statuses = {item["full_name"]: item["invite_status"] for item in response.json()}
        self.assertEqual(statuses, {"No Invite": None, "Pending": "pending", "Failed": "failed", "Accepted": "accepted"})
        self.assertEqual({item["email"] for item in response.json()},
                         {"a@example.test", "b@example.test", "c@example.test", "d@example.test"})


if __name__ == "__main__":
    unittest.main()
