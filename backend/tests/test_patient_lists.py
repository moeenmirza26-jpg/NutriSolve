"""KAN-89: allergen and condition lists on the patient profile API (synthetic data only)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth import current_user
from patients import ProfilePayload, router as patients_router

BASE = {
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "general_health",
    "allergies": "None",
    "medical_conditions": "None",
}


def body(**changes):
    """A valid request body. Sending items clears the matching "Other" text, unless the test sets it."""
    data = {**BASE, **changes}
    if changes.get("allergens") and "allergies" not in changes:
        data["allergies"] = ""
    if changes.get("conditions") and "medical_conditions" not in changes:
        data["medical_conditions"] = ""
    return data


def edit(**changes):
    """A valid PUT body: the profile fields and the time the form was opened with."""
    return {**body(**changes), "expected_updated_at": "2026-12-29T10:00:00Z"}


class ListRuleTests(unittest.TestCase):
    """The rules on the payload itself, without a database."""

    def test_codes_are_accepted_and_duplicates_removed_in_order(self):
        payload = ProfilePayload(**body(allergens=["milk", "peanuts", "milk"],
                                        conditions=["type_2_diabetes", "type_2_diabetes"]))
        self.assertEqual(payload.allergens, ["milk", "peanuts"])
        self.assertEqual(payload.conditions, ["type_2_diabetes"])

    def test_unknown_codes_are_rejected(self):
        with self.assertRaises(ValidationError):
            ProfilePayload(**body(allergens=["bogus"]))
        with self.assertRaises(ValidationError):
            ProfilePayload(**body(conditions=["gout"]))

    def test_lists_may_be_omitted_and_are_then_none(self):
        payload = ProfilePayload(**BASE)
        self.assertIsNone(payload.allergens)
        self.assertIsNone(payload.conditions)

    def test_empty_text_is_allowed_when_the_list_has_items(self):
        payload = ProfilePayload(**body(allergies="", allergens=["milk"],
                                        medical_conditions="   ", conditions=["high_cholesterol"]))
        self.assertEqual(payload.allergies, "")
        self.assertEqual(payload.medical_conditions, "")

    def test_none_with_a_non_empty_list_is_rejected_in_any_case(self):
        for text in ("None", "none", "NONE", " nOnE "):
            with self.subTest(text=text):
                with self.assertRaises(ValidationError):
                    ProfilePayload(**body(allergies=text, allergens=["eggs"]))
                with self.assertRaises(ValidationError):
                    ProfilePayload(**body(medical_conditions=text, conditions=["type_2_diabetes"]))

    def test_other_text_with_items_is_allowed(self):
        payload = ProfilePayload(**body(allergies="Dust mites", allergens=["wheat"]))
        self.assertEqual(payload.allergies, "Dust mites")

    def test_empty_text_without_items_is_rejected(self):
        for lists in ({}, {"allergens": []}):
            with self.subTest(lists=lists):
                with self.assertRaises(ValidationError):
                    ProfilePayload(**body(allergies="", **lists))

    def test_none_with_an_empty_list_is_allowed(self):
        payload = ProfilePayload(**body(allergies="None", allergens=[]))
        self.assertEqual(payload.allergens, [])

    def test_none_text_without_lists_is_still_allowed(self):
        ProfilePayload(**BASE)


class ListEndpointTests(unittest.TestCase):
    """The routes, with the database mocked. Checks what is sent to SQL and who may call what."""

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.user_id = uuid4()
        self.patient_id = uuid4()

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_user(self, role, user_id=None):
        self.app.dependency_overrides[current_user] = lambda: {"id": user_id or self.user_id, "role": role}

    def db(self, *fetchone_values):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = list(fetchone_values)
        cursor.fetchall.return_value = []
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("patients.connect", return_value=connection), cursor

    def stored_row(self, user_id, **extra):
        return {
            "user_id": user_id,
            "date_of_birth": "1990-05-01", "height_cm": 175, "weight_kg": 70,
            "activity_level": "moderate", "dietary_goal": "general_health",
            "allergies": "None", "medical_conditions": "None",
            "allergens": [], "conditions": [],
            **extra,
        }

    def last_params(self, cursor):
        return cursor.execute.call_args_list[-1].args[1]

    # --- patient, own profile ----------------------------------------------

    def test_patient_saves_own_profile_with_lists(self):
        self.as_user("patient")
        row = self.stored_row(self.user_id, allergens=["peanuts"], conditions=["high_blood_pressure"])
        patch_connect, cursor = self.db(row)
        with patch_connect:
            response = self.client.put("/patients/me", json=edit(allergens=["peanuts"],
                                                                  conditions=["high_blood_pressure"]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["allergens"], ["peanuts"])
        self.assertEqual(response.json()["conditions"], ["high_blood_pressure"])
        params = self.last_params(cursor)
        self.assertEqual(params[-5:-1], (["peanuts"], ["high_blood_pressure"], ["peanuts"], ["high_blood_pressure"]))

    def test_patient_update_without_lists_keeps_stored_lists(self):
        self.as_user("patient")
        patch_connect, cursor = self.db({"allergens": [], "conditions": []}, self.stored_row(self.user_id, allergens=["milk"]))
        with patch_connect:
            response = self.client.put("/patients/me", json=edit(allergies="Other: dust"))
        self.assertEqual(response.status_code, 200)
        params = self.last_params(cursor)
        self.assertIsNone(params[-5])  # insert list: omitted, so an empty list is stored
        self.assertIsNone(params[-4])  # insert list (conditions)
        self.assertIsNone(params[-3])  # update: COALESCE keeps the stored allergens
        self.assertIsNone(params[-2])  # update: COALESCE keeps the stored conditions

    def test_empty_list_is_sent_as_empty_and_clears(self):
        self.as_user("patient")
        patch_connect, cursor = self.db({"allergens": [], "conditions": []}, self.stored_row(self.user_id, allergens=[]))
        with patch_connect:
            response = self.client.put("/patients/me", json=edit(allergens=[]))
        self.assertEqual(response.status_code, 200)
        params = self.last_params(cursor)
        self.assertEqual(params[-5], [])
        self.assertEqual(params[-3], [])

    def test_patient_save_from_outdated_data_is_409(self):
        self.as_user("patient")
        patch_connect, cursor = self.db(None)  # the database updated no row: someone else saved first
        with patch_connect:
            response = self.client.put("/patients/me", json=edit(allergens=["milk"], conditions=[],
                                                                 medical_conditions="None"))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.last_params(cursor)[-1].isoformat(), "2026-12-29T10:00:00+00:00")

    def test_patient_save_must_say_when_the_form_was_opened(self):
        self.as_user("patient")
        self.assertEqual(self.client.put("/patients/me", json=body()).status_code, 422)

    def test_unknown_code_over_http_is_422(self):
        self.as_user("patient")
        response = self.client.put("/patients/me", json=edit(allergens=["bogus"]))
        self.assertEqual(response.status_code, 422)

    def test_none_with_items_over_http_is_422(self):
        self.as_user("patient")
        response = self.client.put("/patients/me", json=edit(allergies="NONE", allergens=["eggs"]))
        self.assertEqual(response.status_code, 422)

    # --- dietitian, assigned patient ---------------------------------------

    def test_assigned_dietitian_reads_lists(self):
        dietitian_id = self.user_id
        self.as_user("dietitian")
        row = {**self.stored_row(self.patient_id, allergens=["fish"], conditions=["type_2_diabetes"]),
               "full_name": "Test Patient", "patient_number": 7}
        patch_connect, cursor = self.db(row)
        with patch_connect:
            response = self.client.get(f"/patients/assigned/{self.patient_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["allergens"], ["fish"])
        self.assertEqual(response.json()["conditions"], ["type_2_diabetes"])
        self.assertIn(dietitian_id, cursor.execute.call_args.args[1])

    def test_assigned_dietitian_edits_lists(self):
        self.as_user("dietitian")
        patch_connect, cursor = self.db({"ok": 1}, {"allergens": [], "conditions": []}, self.stored_row(self.patient_id, allergens=["sesame"]))
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}",
                                       json=edit(allergens=["sesame"]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["allergens"], ["sesame"])
        params = self.last_params(cursor)
        self.assertEqual(params[-4], ["sesame"])
        self.assertIsNone(params[-3])

    def test_dietitian_create_without_lists_stores_empty_lists(self):
        self.as_user("dietitian")
        patch_connect, cursor = self.db({"ok": 1}, self.stored_row(self.patient_id))
        with patch_connect:
            response = self.client.post(f"/patients/assigned/{self.patient_id}", json=BASE)
        self.assertEqual(response.status_code, 201)
        params = self.last_params(cursor)
        self.assertIsNone(params[-2])
        self.assertIsNone(params[-1])

    def test_unassigned_dietitian_gets_404_for_read_write_and_create(self):
        self.as_user("dietitian")
        for call in (
            lambda: self.client.get(f"/patients/assigned/{self.patient_id}"),
            lambda: self.client.put(f"/patients/assigned/{self.patient_id}", json=edit(allergens=["milk"])),
            lambda: self.client.post(f"/patients/assigned/{self.patient_id}", json=body(allergens=["milk"])),
        ):
            with self.subTest():
                patch_connect, _ = self.db(None)
                with patch_connect:
                    self.assertEqual(call().status_code, 404)

    def test_admin_is_refused_patient_and_dietitian_routes(self):
        self.as_user("admin")
        self.assertEqual(self.client.get("/patients/assigned").status_code, 403)
        self.assertEqual(self.client.get(f"/patients/assigned/{self.patient_id}").status_code, 403)
        self.assertEqual(self.client.put("/patients/me", json=edit(allergens=["milk"])).status_code, 403)

    def test_dietitian_cannot_use_patient_own_profile_route(self):
        self.as_user("dietitian")
        self.assertEqual(self.client.put("/patients/me", json=edit(allergens=["milk"])).status_code, 403)


if __name__ == "__main__":
    unittest.main()
