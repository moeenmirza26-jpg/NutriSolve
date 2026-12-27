"""Dietitian-created patient accounts, patient numbers and forced password change (synthetic data only).

Database access is mocked. The migration itself was applied and checked against a local backup.
"""

import os
import sys
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import auth
from auth import create_access_token, hash_password
from patients import router as patients_router

SECRET = "synthetic-test-secret-only-1234567890"
TEMP_PASSWORD = "Temp!Pass1"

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


class CreatePatientAccountTests(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.dietitian_id = uuid4()
        self.patient_id = uuid4()

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_role(self, role):
        self.app.dependency_overrides[auth.current_user] = lambda: {"id": self.dietitian_id, "role": role, "full_name": "Synthetic Dietitian"}

    def test_patient_cannot_create_accounts(self):
        self.as_role("patient")
        with patch("patients.connect") as connect:
            response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)
        self.assertEqual(response.status_code, 403)
        connect.assert_not_called()

    def test_invalid_profile_is_rejected_before_any_database_access(self):
        self.as_role("dietitian")
        with patch("patients.connect") as connect:
            response = self.client.post("/patients/accounts", json={**ACCOUNT_BODY, "allergies": " "})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_name_of_only_spaces_is_rejected_before_any_database_access(self):
        self.as_role("dietitian")
        with patch("patients.connect") as connect:
            response = self.client.post("/patients/accounts", json={**ACCOUNT_BODY, "full_name": "   "})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_uppercase_email_is_rejected(self):
        self.as_role("dietitian")
        with patch("patients.connect") as connect:
            response = self.client.post("/patients/accounts", json={**ACCOUNT_BODY, "email": "Patient@Example.com"})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_dietitian_creates_account_profile_and_self_assignment(self):
        self.as_role("dietitian")
        connection, cursor = mock_connection(fetchone={"patient_number": 10})
        with patch("patients.connect", return_value=connection), \
                patch("invites.connect", return_value=MagicMock()), \
                patch("mailer.send_invite_email"):
            response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["patient_number"], 10)
        self.assertEqual(body["email"], ACCOUNT_BODY["email"])
        self.assertEqual(body["invite_status"], "pending")
        # KAN-106: no password is returned any more; the patient sets one through the invite.
        self.assertNotIn("temporary_password", body)

        statements = [c.args[0] for c in cursor.execute.call_args_list]
        self.assertTrue(any("nextval('patient_number_seq')" in s and "FALSE" in s for s in statements))
        self.assertTrue(any("INSERT INTO patient_profiles" in s for s in statements))
        assignment = [c for c in cursor.execute.call_args_list if "dietitian_patient_assignments" in c.args[0]]
        self.assertEqual(len(assignment), 1)
        # The assignment is always to the calling dietitian.
        self.assertEqual(assignment[0].args[1][0], self.dietitian_id)

    def test_duplicate_email_returns_409_and_nothing_is_kept(self):
        self.as_role("dietitian")

        def fail_on_account_insert(sql, params=None):
            if "INSERT INTO auth_users" in sql:
                raise UniqueViolation("duplicate")

        connection, cursor = mock_connection(execute_side_effect=fail_on_account_insert)
        with patch("patients.connect", return_value=connection):
            response = self.client.post("/patients/accounts", json=ACCOUNT_BODY)
        self.assertEqual(response.status_code, 409)
        statements = [c.args[0] for c in cursor.execute.call_args_list]
        self.assertFalse(any("dietitian_patient_assignments" in s for s in statements))


class FirstLoginPasswordChangeTests(unittest.TestCase):

    def setUp(self):
        self.env = patch.dict(os.environ, {"NUTRISOLVE_JWT_SECRET": SECRET})
        self.env.start()
        self.app = FastAPI()
        self.app.include_router(auth.router)
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.user_id = uuid4()
        self.token = create_access_token(self.user_id)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        self.user_row = {
            "id": self.user_id, "full_name": "Synthetic Patient", "email": "p@example.com",
            "role": "patient", "is_active": True, "patient_number": 3, "must_change_password": True,
        }

    def tearDown(self):
        self.client.close()
        self.env.stop()

    def test_flagged_patient_is_blocked_from_normal_endpoints(self):
        connection, _ = mock_connection(fetchone=self.user_row)
        with patch("auth.connect", return_value=connection), patch("patients.connect") as patient_db:
            response = self.client.get("/patients/me", headers=self.headers)
        self.assertEqual(response.status_code, 403)
        self.assertIn("Password change required", response.json()["detail"])
        patient_db.assert_not_called()

    def test_flagged_patient_can_read_own_account_and_see_the_flag(self):
        connection, _ = mock_connection(fetchone=self.user_row)
        with patch("auth.connect", return_value=connection):
            response = self.client.get("/auth/me", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["must_change_password"])
        self.assertEqual(response.json()["patient_number"], 3)

    def test_unflagged_patient_is_not_blocked(self):
        row = {**self.user_row, "must_change_password": False}
        auth_db, _ = mock_connection(fetchone=row)
        patient_db, _ = mock_connection(fetchone=None)
        with patch("auth.connect", return_value=auth_db), patch("patients.connect", return_value=patient_db):
            response = self.client.get("/patients/me", headers=self.headers)
        self.assertEqual(response.status_code, 404)  # reached the handler: no profile saved, but not blocked

    def test_login_tells_the_client_a_change_is_required(self):
        connection, _ = mock_connection(fetchone={
            "id": self.user_id, "password_hash": hash_password(TEMP_PASSWORD),
            "is_active": True, "must_change_password": True,
        })
        with patch("auth.connect", return_value=connection):
            response = self.client.post("/auth/login", json={"email": "p@example.com", "password": TEMP_PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["must_change_password"])

    def test_change_password_with_wrong_current_password_is_refused(self):
        connection, cursor = mock_connection(fetchone=[self.user_row, {"password_hash": hash_password(TEMP_PASSWORD)}])
        with patch("auth.connect", return_value=connection):
            response = self.client.post("/auth/change-password", headers=self.headers,
                                        json={"current_password": "Wrong!Pass1", "new_password": "NewSecret!9"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(any("UPDATE auth_users" in c.args[0] for c in cursor.execute.call_args_list))

    def test_change_password_clears_the_flag(self):
        connection, cursor = mock_connection(fetchone=[self.user_row, {"password_hash": hash_password(TEMP_PASSWORD)}])
        with patch("auth.connect", return_value=connection):
            response = self.client.post("/auth/change-password", headers=self.headers,
                                        json={"current_password": TEMP_PASSWORD, "new_password": "NewSecret!9"})
        self.assertEqual(response.status_code, 204)
        updates = [c for c in cursor.execute.call_args_list if "UPDATE auth_users" in c.args[0]]
        self.assertEqual(len(updates), 1)
        self.assertIn("must_change_password = FALSE", updates[0].args[0])

    def test_new_password_must_meet_rules_and_differ(self):
        connection, _ = mock_connection(fetchone=[self.user_row, {"password_hash": hash_password(TEMP_PASSWORD)}])
        with patch("auth.connect", return_value=connection):
            weak = self.client.post("/auth/change-password", headers=self.headers,
                                    json={"current_password": TEMP_PASSWORD, "new_password": "weakpass"})
        self.assertEqual(weak.status_code, 422)

        connection, _ = mock_connection(fetchone=[self.user_row, {"password_hash": hash_password(TEMP_PASSWORD)}])
        with patch("auth.connect", return_value=connection):
            same = self.client.post("/auth/change-password", headers=self.headers,
                                    json={"current_password": TEMP_PASSWORD, "new_password": TEMP_PASSWORD})
        self.assertEqual(same.status_code, 422)


class RegistrationNumberingTests(unittest.TestCase):

    def test_public_registration_assigns_the_next_patient_number(self):
        app = FastAPI()
        app.include_router(auth.router)
        client = TestClient(app)
        connection, cursor = mock_connection(fetchone={
            "id": uuid4(), "full_name": "Synthetic Person", "email": "new@example.com", "role": "patient",
            "patient_number": 11, "must_change_password": False,
        })
        with patch("auth.connect", return_value=connection):
            response = client.post("/auth/register", json={
                "full_name": "Synthetic Person", "email": "new@example.com", "password": "Abcdefg!",
            })
        self.assertEqual(response.status_code, 201)
        self.assertIn("nextval('patient_number_seq')", cursor.execute.call_args.args[0])
        self.assertEqual(response.json()["role"], "patient")
        client.close()


if __name__ == "__main__":
    unittest.main()
