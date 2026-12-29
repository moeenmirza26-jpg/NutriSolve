"""The sex used by the energy equation, saved on the patient profile (synthetic data only)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import current_user
from patients import router as patients_router

BODY = {
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "maintenance",
    "allergies": "None",
    "medical_conditions": "None",
    "expected_updated_at": None,
}


class PatientSexTests(unittest.TestCase):

    def setUp(self):
        app = FastAPI()
        app.include_router(patients_router)
        self.user_id = uuid4()
        app.dependency_overrides[current_user] = lambda: {"id": self.user_id, "role": "patient"}
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def save(self, **changes):
        """PUT the own profile. Returns the response and the values sent to the database."""
        connection = MagicMock()
        cursor = MagicMock()
        # First the stored lists (checked because the answers are "None"), then the saved row.
        cursor.fetchone.side_effect = [
            {"allergens": [], "conditions": []},
            {"user_id": self.user_id, "equation_sex": changes.get("equation_sex")},
        ]
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        with patch("patients.connect", return_value=connection):
            response = self.client.put("/patients/me", json={**BODY, **changes})
        sent = cursor.execute.call_args.args[1] if cursor.execute.called else None
        return response, sent

    def test_each_value_is_saved_and_returned(self):
        for sex in ("male", "female"):
            with self.subTest(sex=sex):
                response, sent = self.save(equation_sex=sex)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["equation_sex"], sex)
                self.assertIn(sex, sent)

    def test_the_field_may_be_left_out(self):
        response, _ = self.save()
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["equation_sex"])

    def test_any_other_value_is_rejected_before_the_database(self):
        for sex in ("", "Male", "other"):
            with self.subTest(sex=sex):
                response, sent = self.save(equation_sex=sex)
                self.assertEqual(response.status_code, 422)
                self.assertIsNone(sent)


if __name__ == "__main__":
    unittest.main()
