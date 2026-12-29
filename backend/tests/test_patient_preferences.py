"""KAN-92: food preferences and daily budget API (synthetic data only)."""

import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import patients
from auth import current_user
from patients import router as patients_router

OPENED_AT = "2026-12-27T00:00:00.123456+00:00"
GOOD = {"diet_type": "vegetarian", "liked_foods": ["Dal"], "disliked_foods": ["Karela"], "daily_budget_pkr": 1500,
        "expected_updated_at": OPENED_AT}


def body(**changes):
    """A full PUT body. Drop a key with None-free usage: pass the key as a sentinel by removing it afterwards."""
    data = {**GOOD, **changes}
    for key in [k for k, v in changes.items() if v is _MISSING]:
        data.pop(key)
    return data


_MISSING = object()


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.user_id = uuid4()
        self.patient_id = uuid4()
        # Any database call not wrapped by self.db() fails the test, so tests never reach a real database.
        guard = patch("patients.connect", side_effect=AssertionError("test made an unmocked database call"))
        guard.start()
        self.addCleanup(guard.stop)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_user(self, role, user_id=None):
        self.app.dependency_overrides[current_user] = lambda: {"id": user_id or self.user_id, "role": role}

    def db(self, *fetchone_values):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = list(fetchone_values)
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("patients.connect", return_value=connection), cursor

    def saved_row(self, patient_id, **extra):
        return {"patient_id": patient_id, "diet_type": "vegetarian", "liked_foods": ["Dal"],
                "disliked_foods": ["Karela"], "daily_budget_pkr": 1500, "updated_at": "2026-12-27T00:00:00+00:00",
                **extra}

    def write_params(self, cursor):
        return cursor.execute.call_args_list[-1].args[1]

    def write_sql(self, cursor):
        return cursor.execute.call_args_list[-1].args[0]

    # --- patient, own preferences --------------------------------------

    def test_patient_gets_empty_values_when_nothing_saved(self):
        self.as_user("patient")
        patch_connect, _ = self.db(None)
        with patch_connect:
            response = self.client.get("/patients/me/preferences")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"patient_id": None, "diet_type": None, "liked_foods": [],
                                           "disliked_foods": [], "daily_budget_pkr": None, "updated_at": None})

    def test_patient_saves_and_reads_own_preferences(self):
        self.as_user("patient")
        patch_connect, cursor = self.db(self.saved_row(self.user_id))
        with patch_connect:
            response = self.client.put("/patients/me/preferences", json=body())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["liked_foods"], ["Dal"])
        params = self.write_params(cursor)
        self.assertEqual(params["patient_id"], self.user_id)  # the record belongs to the patient
        self.assertEqual(params["updated_by"], self.user_id)  # updated_by is the patient who saved

        patch_connect, _ = self.db(self.saved_row(self.user_id))
        with patch_connect:
            response = self.client.get("/patients/me/preferences")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["diet_type"], "vegetarian")

    def test_every_update_sets_updated_at_and_updated_by(self):
        self.as_user("patient")
        patch_connect, cursor = self.db(self.saved_row(self.user_id))
        with patch_connect:
            self.client.put("/patients/me/preferences", json=body())
        sql = self.write_sql(cursor)
        self.assertIn("updated_at=NOW()", sql)
        self.assertIn("updated_by=%(updated_by)s", sql)

    # --- saves made from outdated data -----------------------------------

    def test_update_writes_only_the_version_the_form_was_opened_with(self):
        self.as_user("patient")
        patch_connect, cursor = self.db(self.saved_row(self.user_id))
        with patch_connect:
            self.client.put("/patients/me/preferences", json=body())
        self.assertIn("AND updated_at=%(expected_updated_at)s", self.write_sql(cursor))
        self.assertEqual(self.write_params(cursor)["expected_updated_at"], datetime.fromisoformat(OPENED_AT))

    def test_first_save_never_overwrites_a_record_saved_meanwhile(self):
        self.as_user("patient")
        patch_connect, cursor = self.db(self.saved_row(self.user_id))
        with patch_connect:
            response = self.client.put("/patients/me/preferences", json=body(expected_updated_at=None))
        self.assertEqual(response.status_code, 200)
        self.assertIn("ON CONFLICT (patient_id) DO NOTHING", self.write_sql(cursor))

    def test_outdated_save_is_409_for_patient_and_dietitian(self):
        for expected in (OPENED_AT, None):
            with self.subTest(expected=expected):
                self.as_user("patient")
                patch_connect, _ = self.db(None)  # no row written
                with patch_connect:
                    response = self.client.put("/patients/me/preferences", json=body(expected_updated_at=expected))
                self.assertEqual(response.status_code, 409)
                self.as_user("dietitian")
                patch_connect, _ = self.db({"ok": 1}, None)
                with patch_connect:
                    response = self.client.put(f"/patients/assigned/{self.patient_id}/preferences",
                                               json=body(expected_updated_at=expected))
                self.assertEqual(response.status_code, 409)

    def test_expected_updated_at_needs_a_time_zone(self):
        self.as_user("patient")
        response = self.client.put("/patients/me/preferences", json=body(expected_updated_at="2026-12-27T00:00:00"))
        self.assertEqual(response.status_code, 422)

    # --- dietitian, assigned patient -------------------------------------

    def test_assigned_dietitian_reads_and_edits(self):
        dietitian = self.user_id
        self.as_user("dietitian")
        patch_connect, _ = self.db({"ok": 1}, self.saved_row(self.patient_id))
        with patch_connect:
            response = self.client.get(f"/patients/assigned/{self.patient_id}/preferences")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["daily_budget_pkr"], 1500)

        patch_connect, cursor = self.db({"ok": 1}, self.saved_row(self.patient_id))
        with patch_connect:
            response = self.client.put(f"/patients/assigned/{self.patient_id}/preferences", json=body(daily_budget_pkr=900))
        self.assertEqual(response.status_code, 200)
        params = self.write_params(cursor)
        self.assertEqual(params["patient_id"], self.patient_id)
        self.assertEqual(params["updated_by"], dietitian)  # updated_by is the dietitian who saved

    def test_unassigned_dietitian_gets_404_for_read_and_write(self):
        self.as_user("dietitian")
        patch_connect, _ = self.db(None)
        with patch_connect:
            self.assertEqual(self.client.get(f"/patients/assigned/{self.patient_id}/preferences").status_code, 404)
        patch_connect, cursor = self.db(None)
        with patch_connect:
            self.assertEqual(self.client.put(f"/patients/assigned/{self.patient_id}/preferences", json=body()).status_code, 404)
        self.assertEqual(cursor.execute.call_count, 1)  # only the assignment check ran; nothing was written

    # --- roles ------------------------------------------------------------

    def test_admin_is_refused(self):
        self.as_user("admin")
        self.assertEqual(self.client.get("/patients/me/preferences").status_code, 403)
        self.assertEqual(self.client.put("/patients/me/preferences", json=body()).status_code, 403)
        self.assertEqual(self.client.get(f"/patients/assigned/{self.patient_id}/preferences").status_code, 403)
        self.assertEqual(self.client.put(f"/patients/assigned/{self.patient_id}/preferences", json=body()).status_code, 403)

    def test_patient_cannot_use_dietitian_routes_and_dietitian_cannot_use_patient_routes(self):
        self.as_user("patient")
        self.assertEqual(self.client.get(f"/patients/assigned/{self.patient_id}/preferences").status_code, 403)
        self.as_user("dietitian")
        self.assertEqual(self.client.get("/patients/me/preferences").status_code, 403)

    def test_signed_out_is_refused(self):
        self.assertIn(self.client.get("/patients/me/preferences").status_code, (401, 403))
        self.assertIn(self.client.put("/patients/me/preferences", json=body()).status_code, (401, 403))

    # --- the whole-record rule ----------------------------------------------

    def test_put_with_a_missing_field_is_422(self):
        self.as_user("patient")
        for field in ("diet_type", "liked_foods", "disliked_foods", "daily_budget_pkr", "expected_updated_at"):
            with self.subTest(missing=field):
                response = self.client.put("/patients/me/preferences", json=body(**{field: _MISSING}))
                self.assertEqual(response.status_code, 422)

    def test_put_accepts_null_and_empty_values(self):
        self.as_user("patient")
        patch_connect, _ = self.db(self.saved_row(self.user_id, diet_type=None, liked_foods=[], disliked_foods=[],
                                                  daily_budget_pkr=None))
        with patch_connect:
            response = self.client.put("/patients/me/preferences", json={
                "diet_type": None, "liked_foods": [], "disliked_foods": [], "daily_budget_pkr": None,
                "expected_updated_at": None})
        self.assertEqual(response.status_code, 200)

    def test_unknown_field_is_422(self):
        self.as_user("patient")
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(favourite_colour="blue")).status_code, 422)

    # --- diet type and budget ------------------------------------------------

    def test_diet_codes_accepted_and_others_rejected(self):
        self.as_user("patient")
        for code in ("no_restriction", "vegetarian", "no_beef", "no_fish"):
            with self.subTest(code=code):
                patch_connect, _ = self.db(self.saved_row(self.user_id))
                with patch_connect:
                    self.assertEqual(self.client.put("/patients/me/preferences", json=body(diet_type=code)).status_code, 200)
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(diet_type="keto")).status_code, 422)

    def test_budget_range_is_200_to_10000(self):
        self.as_user("patient")
        for amount in (200, 10000):
            with self.subTest(amount=amount):
                patch_connect, _ = self.db(self.saved_row(self.user_id))
                with patch_connect:
                    self.assertEqual(self.client.put("/patients/me/preferences", json=body(daily_budget_pkr=amount)).status_code, 200)
        for amount in (199, 10001):
            with self.subTest(amount=amount):
                self.assertEqual(self.client.put("/patients/me/preferences", json=body(daily_budget_pkr=amount)).status_code, 422)

    # --- food lists -----------------------------------------------------------

    def test_duplicates_are_removed_ignoring_capitals_and_spaces(self):
        payload = patients.FoodPreferencesPayload(**body(liked_foods=["Pork ", "pork", "  PORK", "Beef"]))
        self.assertEqual(payload.liked_foods, ["Pork", "Beef"])

    def test_blank_items_are_422(self):
        self.as_user("patient")
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(liked_foods=["   "])).status_code, 422)
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(disliked_foods=[""])).status_code, 422)

    def test_item_length_limit_is_50(self):
        self.as_user("patient")
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(liked_foods=["a" * 51])).status_code, 422)
        patch_connect, _ = self.db(self.saved_row(self.user_id))
        with patch_connect:
            self.assertEqual(self.client.put("/patients/me/preferences", json=body(liked_foods=["a" * 50])).status_code, 200)

    def test_at_most_30_items_per_list(self):
        self.as_user("patient")
        too_many = [f"food {i}" for i in range(31)]
        self.assertEqual(self.client.put("/patients/me/preferences", json=body(liked_foods=too_many)).status_code, 422)
        patch_connect, _ = self.db(self.saved_row(self.user_id))
        with patch_connect:
            ok = self.client.put("/patients/me/preferences", json=body(liked_foods=too_many[:30]))
        self.assertEqual(ok.status_code, 200)

    def test_same_food_in_both_lists_is_422_ignoring_case_and_spaces(self):
        self.as_user("patient")
        response = self.client.put("/patients/me/preferences",
                                   json=body(liked_foods=["  Rice  "], disliked_foods=["rice"]))
        self.assertEqual(response.status_code, 422)
        patch_connect, _ = self.db(self.saved_row(self.user_id))
        with patch_connect:
            response = self.client.put("/patients/me/preferences",
                                       json=body(liked_foods=["Dal"], disliked_foods=["Karela"]))
        self.assertEqual(response.status_code, 200)  # different foods are fine


if __name__ == "__main__":
    unittest.main()
