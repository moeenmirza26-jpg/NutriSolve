"""KAN-59: Patient access permissions using synthetic data."""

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


class PatientPermissionTests(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)

        self.patient_id = uuid4()
        self.dietitian_id = uuid4()

        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def set_role(self, role):
        self.app.dependency_overrides[current_user] = (
            lambda: {
                "id": self.dietitian_id,
                "role": role
            }
        )

    def test_patient_cannot_access_dietitian_records(self):
        self.set_role("patient")

        response = self.client.get("/patients/assigned")

        self.assertEqual(response.status_code, 403)

    def test_dietitian_cannot_access_unassigned_patient(self):
        self.set_role("dietitian")

        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = None

        mock_connection.__enter__.return_value = mock_connection
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

        with patch("patients.connect", return_value=mock_connection):
            response = self.client.get(
                f"/patients/assigned/{self.patient_id}"
            )

        self.assertEqual(response.status_code, 404)

    def test_dietitian_can_access_assigned_patient(self):
        self.set_role("dietitian")

        synthetic_profile = {
            "user_id": self.patient_id,
            "full_name": "Synthetic Patient",
            "patient_number": 1,
            "date_of_birth": None,
            "height_cm": None,
            "weight_kg": None,
            "activity_level": None,
            "dietary_goal": None,
            "allergies": "",
            "medical_conditions": ""
        }

        mock_connection = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = synthetic_profile

        mock_connection.__enter__.return_value = mock_connection
        mock_connection.cursor.return_value.__enter__.return_value = mock_cursor

        with patch("patients.connect", return_value=mock_connection):
            response = self.client.get(
                f"/patients/assigned/{self.patient_id}"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["user_id"],
            str(self.patient_id)
        )
        self.assertEqual(response.json()["full_name"], "Synthetic Patient")


if __name__ == "__main__":
    unittest.main()