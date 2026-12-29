"""KAN-44: required patient profile fields on the patient and dietitian write endpoints (synthetic data only)."""

import sys
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import current_user
from patients import router as patients_router, ProfilePayload

VALID = {
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "general_health",
    "allergies": "None",
    "medical_conditions": "None",
}
REQUIRED = list(VALID)
EDIT = {**VALID, "expected_updated_at": "2026-12-29T10:00:00Z"}


class RequiredProfileFieldTests(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.user_id = uuid4()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_role(self, role):
        self.app.dependency_overrides[current_user] = lambda: {"id": self.user_id, "role": role}

    # --- model-level rules -------------------------------------------------

    def test_complete_payload_is_accepted(self):
        ProfilePayload(**VALID)

    def test_each_required_field_must_be_present(self):
        for field in REQUIRED:
            with self.subTest(field=field):
                body = {k: v for k, v in VALID.items() if k != field}
                with self.assertRaises(ValidationError):
                    ProfilePayload(**body)

    def test_blank_allergies_and_conditions_are_rejected(self):
        for field in ("allergies", "medical_conditions"):
            for blank in ("", "   "):
                with self.subTest(field=field, value=blank):
                    with self.assertRaises(ValidationError):
                        ProfilePayload(**{**VALID, field: blank})

    def test_none_answer_is_accepted_and_trimmed(self):
        payload = ProfilePayload(**{**VALID, "allergies": "  None  ", "medical_conditions": "None"})
        self.assertEqual(payload.allergies, "None")

    # --- endpoint-level rules: rejected before any database access ----------

    def test_patient_profile_save_rejects_missing_required_field(self):
        self.as_role("patient")
        body = {k: v for k, v in EDIT.items() if k != "dietary_goal"}
        with patch("patients.connect") as connect:
            response = self.client.put("/patients/me", json=body)
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_patient_profile_save_rejects_blank_allergies(self):
        self.as_role("patient")
        with patch("patients.connect") as connect:
            response = self.client.put("/patients/me", json={**EDIT, "allergies": " "})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_dietitian_create_rejects_missing_required_field(self):
        self.as_role("dietitian")
        body = {k: v for k, v in VALID.items() if k != "date_of_birth"}
        with patch("patients.connect") as connect:
            response = self.client.post(f"/patients/assigned/{uuid4()}", json=body)
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()

    def test_dietitian_edit_rejects_blank_medical_conditions(self):
        self.as_role("dietitian")
        with patch("patients.connect") as connect:
            response = self.client.put(f"/patients/assigned/{uuid4()}", json={**EDIT, "medical_conditions": ""})
        self.assertEqual(response.status_code, 422)
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
