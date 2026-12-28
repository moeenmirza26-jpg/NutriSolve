"""KAN-107: patient invites against a real PostgreSQL (synthetic data only). Test IDs D01 to D10.

THESE TESTS WRITE TO AND EMPTY THE ACCOUNT TABLES. They are skipped unless NUTRISOLVE_TEST_DATABASE_URL
names a database called nutrisolve_kan107_test on this computer. DATABASE_URL and backend/.env are not used.
The mail server is mocked, so no email is sent.
"""
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import auth
from patients import router as patients_router

TEST_DATABASE_URL = os.environ.get("NUTRISOLVE_TEST_DATABASE_URL", "")
TEST_DATABASE_NAME = "nutrisolve_kan107_test"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
SCHEMAS = ("auth_schema.sql", "patient_accounts_schema.sql", "patient_schema.sql",
           "patient_conditions_schema.sql", "patient_invites_schema.sql")
SETTINGS = {
    "NUTRISOLVE_JWT_SECRET": "synthetic-test-secret-only-1234567890",
    "SMTP_HOST": "smtp.example.test",
    "SMTP_PORT": "587",
    "SMTP_USERNAME": "sender@example.test",
    "SMTP_PASSWORD": "synthetic-smtp-password-123",
    "APP_BASE_URL": "https://app.example.test",
}
PASSWORD = "NewSecret!9"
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


def is_throwaway_database(url: str) -> bool:
    if not url:
        return False
    info = conninfo_to_dict(url)
    return (info.get("host") in LOCAL_HOSTS and info.get("hostaddr", "127.0.0.1") in LOCAL_HOSTS
            and info.get("dbname") == TEST_DATABASE_NAME)


def connect_to_test_database():
    return psycopg.connect(TEST_DATABASE_URL, connect_timeout=3)


def apply_schemas() -> None:
    for name in SCHEMAS:
        with connect_to_test_database() as conn:
            conn.execute((BACKEND / name).read_text(encoding="utf-8"))


@unittest.skipUnless(is_throwaway_database(TEST_DATABASE_URL),
                     "NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database")
class InviteDatabaseTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        apply_schemas()

    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, SETTINGS).start()
        patch("mailer.dotenv_values", return_value={}).start()
        self.smtp_class = patch("mailer.smtplib.SMTP").start()
        self.server = self.smtp_class.return_value.__enter__.return_value
        for module in ("auth", "patients", "invites"):
            patch(f"{module}.connect", connect_to_test_database).start()

        self.query("TRUNCATE auth_users CASCADE")
        self.app = FastAPI()
        self.app.include_router(auth.router)
        self.app.include_router(patients_router)
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.dietitian = self.add_dietitian("dietitian@example.test")

    # Helpers

    def query(self, sql, params=None):
        with connect_to_test_database() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall() if cur.description else []

    def add_dietitian(self, email):
        dietitian_id = uuid4()
        self.query("""INSERT INTO auth_users (id, full_name, email, password_hash, role)
                      VALUES (%s, 'Synthetic Dietitian', %s, 'not-a-real-hash', 'dietitian')""",
                   (dietitian_id, email))
        return dietitian_id

    def signed_in(self, user_id):
        return {"Authorization": f"Bearer {auth.create_access_token(user_id)}"}

    def create(self, **changes):
        return self.client.post("/patients/accounts", json={**ACCOUNT_BODY, **changes},
                                headers=self.signed_in(self.dietitian))

    def resend(self, patient_id, body=None, dietitian=None):
        return self.client.post(f"/patients/assigned/{patient_id}/invite", json=body or {},
                                headers=self.signed_in(dietitian or self.dietitian))

    def last_token(self):
        content = self.server.send_message.call_args.args[0].get_content()
        return content.split("#token=", 1)[1].split()[0]

    def new_patient(self):
        response = self.create()
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["patient_id"], self.last_token()

    def check(self, token):
        return self.client.post("/auth/invite/check", json={"token": token})

    def accept(self, token, client=None):
        return (client or self.client).post("/auth/invite/accept",
                                            json={"token": token, "new_password": PASSWORD})

    def password_hash(self, patient_id):
        return self.query("SELECT password_hash FROM auth_users WHERE id=%s", (patient_id,))[0][0]

    def counts(self):
        return tuple(self.query(f"SELECT COUNT(*) FROM {table}")[0][0] for table in
                     ("auth_users", "patient_profiles", "dietitian_patient_assignments", "patient_invites"))

    # Tests

    def test_d01_schemas_apply_again_without_losing_data(self):
        self.new_patient()
        before = self.counts()
        apply_schemas()
        self.assertEqual(self.counts(), before)

    def test_d02_create_check_accept_and_sign_in(self):
        patient_id, token = self.new_patient()
        self.assertEqual(self.check(token).status_code, 200)
        self.assertEqual(self.accept(token).status_code, 204)

        login = self.client.post("/auth/login", json={"email": ACCOUNT_BODY["email"], "password": PASSWORD})

        self.assertEqual(login.status_code, 200, login.text)
        self.assertFalse(login.json()["must_change_password"])
        sent, accepted_at, stored = self.query(
            "SELECT sent, accepted_at, token_hash FROM patient_invites WHERE patient_id=%s", (patient_id,))[0]
        self.assertTrue(sent)
        self.assertIsNotNone(accepted_at)
        self.assertNotEqual(stored, token)

    def test_d03_a_link_works_only_once(self):
        patient_id, token = self.new_patient()
        self.assertEqual(self.accept(token).status_code, 204)
        first_hash = self.password_hash(patient_id)

        self.assertEqual(self.accept(token).status_code, 410)
        self.assertEqual(self.check(token).status_code, 410)
        self.assertEqual(self.password_hash(patient_id), first_hash)
        self.assertEqual(self.resend(patient_id).status_code, 409)

    def test_d04_two_accepts_at_the_same_time_give_one_success(self):
        _, token = self.new_patient()
        barrier = threading.Barrier(2, timeout=10)

        def connect_together():
            barrier.wait()
            return connect_to_test_database()

        patch("auth.connect", connect_together).start()
        results = []

        def run():
            with TestClient(self.app, raise_server_exceptions=False) as client:
                results.append(self.accept(token, client).status_code)

        threads = [threading.Thread(target=run) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        self.assertEqual(sorted(results), [204, 410])

    def test_d05_resend_replaces_the_old_link(self):
        patient_id, old_token = self.new_patient()
        self.assertEqual(self.resend(patient_id).status_code, 200)
        new_token = self.last_token()

        self.assertNotEqual(new_token, old_token)
        self.assertEqual(self.check(old_token).status_code, 404)
        self.assertEqual(self.accept(old_token).status_code, 404)
        self.assertEqual(self.accept(new_token).status_code, 204)

    def test_d06_duplicate_email_keeps_nothing_half_saved(self):
        patient_id, token = self.new_patient()
        before = self.counts()

        self.assertEqual(self.create().status_code, 409)
        self.assertEqual(self.counts(), before)

        self.add_dietitian("taken.address@example.com")  # the app refuses .test addresses
        taken = self.resend(patient_id, {"email": "taken.address@example.com"})
        self.assertEqual(taken.status_code, 409, taken.text)
        email = self.query("SELECT email FROM auth_users WHERE id=%s", (patient_id,))[0][0]
        self.assertEqual(email, ACCOUNT_BODY["email"])
        self.assertEqual(self.check(token).status_code, 200)  # the first link still works

    def test_d07_unassigned_dietitian_gets_404(self):
        patient_id, token = self.new_patient()
        other = self.add_dietitian("other.dietitian@example.test")

        self.assertEqual(self.resend(patient_id, dietitian=other).status_code, 404)
        self.assertEqual(self.check(token).status_code, 200)

    def test_d07_deactivated_patient_cannot_be_invited_or_use_a_link(self):
        patient_id, token = self.new_patient()
        self.query("UPDATE auth_users SET is_active=FALSE WHERE id=%s", (patient_id,))

        self.assertEqual(self.resend(patient_id).status_code, 404)
        self.assertEqual(self.check(token).status_code, 404)
        self.assertEqual(self.accept(token).status_code, 404)

    def test_d07_deactivated_dietitian_cannot_send_invites(self):
        patient_id, _ = self.new_patient()
        self.query("UPDATE auth_users SET is_active=FALSE WHERE id=%s", (self.dietitian,))
        self.server.reset_mock()

        self.assertEqual(self.resend(patient_id).status_code, 401)
        self.server.send_message.assert_not_called()

    def test_d08_expired_link_changes_nothing(self):
        patient_id, token = self.new_patient()
        self.query("UPDATE patient_invites SET expires_at = NOW() - INTERVAL '1 minute'")
        before = self.password_hash(patient_id)

        self.assertEqual(self.check(token).status_code, 410)
        self.assertEqual(self.accept(token).status_code, 410)
        self.assertEqual(self.password_hash(patient_id), before)

    def test_d09_failed_send_keeps_the_account_with_sent_false(self):
        self.smtp_class.side_effect = ConnectionRefusedError()

        response = self.create()

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["invite_status"], "failed")
        self.assertEqual(self.query("SELECT sent FROM patient_invites"), [(False,)])
        roster = self.client.get("/patients/roster", headers=self.signed_in(self.dietitian))
        self.assertEqual([item["invite_status"] for item in roster.json()], ["failed"])

    def test_d10_nul_in_the_patient_name_is_a_client_error(self):
        before = self.counts()

        response = self.create(full_name="Synthetic\u0000Patient")

        self.assertEqual(self.counts(), before)
        self.assertTrue(400 <= response.status_code < 500, f"got {response.status_code}")


if __name__ == "__main__":
    unittest.main()
