"""KAN-13: dietitians can create and edit profiles of assigned patients (synthetic data only)."""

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


BODY = {
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "general_health",
    "allergies": "None",
    "medical_conditions": "None",
}
OPENED_AT = "2026-12-29T10:00:00Z"
EDIT = {**BODY, "expected_updated_at": OPENED_AT}


class AssignedPatientWriteTests(unittest.TestCase):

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
            lambda: {"id": self.dietitian_id, "role": role}
        )

    def mock_db(self, fetchone_side_effect):
        """Return a patched connect() whose cursor.fetchone yields the given values in order."""
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = fetchone_side_effect
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("patients.connect", return_value=connection), cursor

    def stored_row(self):
        return {"user_id": self.patient_id, **{k: v for k, v in BODY.items()}}

    # --- authorization -------------------------------------------------

    def test_patient_cannot_create_or_edit_assigned_profile(self):
        self.set_role("patient")
        url = f"/patients/assigned/{self.patient_id}"
        self.assertEqual(self.client.post(url, json=BODY).status_code, 403)
        self.assertEqual(self.client.put(url, json=EDIT).status_code, 403)

    def test_unauthenticated_write_is_rejected(self):
        url = f"/patients/assigned/{self.patient_id}"
        self.assertIn(self.client.post(url, json=BODY).status_code, (401, 403))
        self.assertIn(self.client.put(url, json=EDIT).status_code, (401, 403))

    # --- create ---------------------------------------------------------

    def test_dietitian_creates_profile_for_assigned_patient(self):
        self.set_role("dietitian")
        patch_connect, cursor = self.mock_db([{"ok": 1}, self.stored_row()])
        with patch_connect:
            response = self.client.post(f"/patients/assigned/{self.patient_id}", json=BODY)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user_id"], str(self.patient_id))
        self.assertEqual(response.json()["dietary_goal"], "general_health")

    def test_create_for_unassigned_patient_returns_404(self):
        self.set_role("dietitian")
        patch_connect, cursor = self.mock_db([None])
        with patch_connect:
            response = self.client.post(f"/patients/assigned/{self.patient_id}", json=BODY)
        self.assertEqual(response.status_code, 404)
        cursor.execute.assert_called_once()  # no INSERT attempted

    def test_create_when_profile_already_exists_returns_409(self):
        self.set_role("dietitian")
        patch_connect, _ = self.mock_db([{"ok": 1}, None])  # assigned, but INSERT ... DO NOTHING returned no row
        with patch_connect:
            response = self.client.post(f"/patients/assigned/{self.patient_id}", json=BODY)
        self.assertEqual(response.status_code, 409)

    # --- edit -----------------------------------------------------------

    def test_dietitian_edits_assigned_patient_profile(self):
        self.set_role("dietitian")
        updated = {**self.stored_row(), "weight_kg": 68.5}
        patch_connect, _ = self.mock_db([{"ok": 1}, {"allergens": [], "conditions": []}, updated])
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}",
                                       json={**EDIT, "weight_kg": 68.5})
        self.assertEqual(response.status_code, 200)
        # Decimal fields serialize as strings, matching the existing /patients/me response.
        self.assertEqual(float(response.json()["weight_kg"]), 68.5)

    def test_edit_for_unassigned_patient_returns_404(self):
        self.set_role("dietitian")
        patch_connect, cursor = self.mock_db([None])
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}", json=EDIT)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(cursor.execute.call_count, 1)  # only the assignment check ran

    def test_edit_when_no_profile_exists_returns_404(self):
        self.set_role("dietitian")
        patch_connect, _ = self.mock_db([{"ok": 1}, None, None, None])  # assigned, no stored lists, no row updated, no profile
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}", json=EDIT)
        self.assertEqual(response.status_code, 404)

    def test_edit_from_outdated_data_returns_409(self):
        self.set_role("dietitian")
        # Assigned, stored lists, no row updated, but the profile exists: someone else saved first.
        patch_connect, _ = self.mock_db([{"ok": 1}, {"allergens": [], "conditions": []}, None, {"ok": 1}])
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}", json=EDIT)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "This profile has changed since you opened it")

    def test_edit_without_the_opened_time_is_rejected(self):
        self.set_role("dietitian")
        response = self.client.put(f"/patients/assigned/{self.patient_id}", json=BODY)
        self.assertEqual(response.status_code, 422)

    # --- validation -----------------------------------------------------

    def test_invalid_payload_is_rejected_before_database_access(self):
        self.set_role("dietitian")
        patch_connect, _ = self.mock_db([])
        with patch_connect as connect_mock:
            response = self.client.put(f"/patients/assigned/{self.patient_id}",
                                       json={**EDIT, "activity_level": "couch_potato"})
        self.assertEqual(response.status_code, 422)
        connect_mock.assert_not_called()

    def test_unknown_fields_are_rejected(self):
        self.set_role("dietitian")
        response = self.client.post(f"/patients/assigned/{self.patient_id}",
                                    json={**BODY, "is_admin": True})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
