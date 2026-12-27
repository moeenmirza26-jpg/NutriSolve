"""KAN-43: dietitian roster of assigned patients, including those without a profile (synthetic data only)."""

import sys
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch, MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import current_user
from patients import router as patients_router


class PatientRosterTests(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.dietitian_id = uuid4()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def set_role(self, role):
        self.app.dependency_overrides[current_user] = (
            lambda: {"id": self.dietitian_id, "role": role}
        )

    def mock_db(self, fetchall_value):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.return_value = fetchall_value
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("patients.connect", return_value=connection), cursor

    def test_patient_cannot_read_roster(self):
        self.set_role("patient")
        self.assertEqual(self.client.get("/patients/roster").status_code, 403)

    def test_roster_lists_patients_with_and_without_profiles(self):
        self.set_role("dietitian")
        rows = [
            {"patient_id": uuid4(), "full_name": "Synthetic Ayesha", "email": "ayesha@example.test",
             "patient_number": 1, "has_profile": True, "sent": None, "accepted_at": None, "expires_at": None},
            {"patient_id": uuid4(), "full_name": "Synthetic Bilal", "email": "bilal@example.test",
             "patient_number": 2, "has_profile": False, "sent": None, "accepted_at": None, "expires_at": None},
        ]
        patch_connect, cursor = self.mock_db(rows)
        with patch_connect:
            response = self.client.get("/patients/roster")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([item["full_name"] for item in body], ["Synthetic Ayesha", "Synthetic Bilal"])
        self.assertEqual([item["has_profile"] for item in body], [True, False])
        # The query is scoped to the logged-in dietitian.
        self.assertEqual(cursor.execute.call_args.args[1], (self.dietitian_id,))

    def test_roster_is_empty_when_no_assignments(self):
        self.set_role("dietitian")
        patch_connect, _ = self.mock_db([])
        with patch_connect:
            response = self.client.get("/patients/roster")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])


if __name__ == "__main__":
    unittest.main()
