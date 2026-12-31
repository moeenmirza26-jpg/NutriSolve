"""KAN-91: validation of medical conditions and allergies (synthetic data only).

Database access is mocked, so the SQL constraints and the stored result of a write are not exercised here.
"""

import re
import sys
import unittest
from pathlib import Path
from typing import get_args
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from auth import current_user
from patients import AllergenCode, ConditionCode, ProfilePayload, router as patients_router

# Written out here, as documented in backend/README.md, so that a removed or renamed code is noticed.
ALLERGENS = ["peanuts", "tree_nuts", "milk", "eggs", "wheat", "fish", "shellfish", "sesame"]
CONDITIONS = ["high_blood_pressure", "type_2_diabetes", "high_cholesterol"]

BASE = {
    "date_of_birth": "1990-05-01",
    "height_cm": 175,
    "weight_kg": 70,
    "activity_level": "moderate",
    "dietary_goal": "general_health",
    "allergies": "None",
    "medical_conditions": "None",
}
ACCOUNT = {**BASE, "full_name": "Synthetic Patient", "email": "synthetic.patient@example.com"}
TEXT_FIELDS = ("allergies", "medical_conditions")
# Required on every update, so that a 422 comes from the value under test and not from a missing field.
UPDATE = {"expected_updated_at": "2026-01-01T00:00:00+00:00"}


class ApiTestCase(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        self.client = TestClient(self.app)
        self.user_id = uuid4()
        self.patient_id = uuid4()

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_role(self, role):
        self.app.dependency_overrides[current_user] = (
            lambda: {"id": self.user_id, "role": role, "full_name": "Synthetic User"}
        )

    def mock_db(self, fetchone=None, fetchall=None):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = fetchone
        cursor.fetchall.return_value = fetchall or []
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("patients.connect", return_value=connection), cursor

    def stored_row(self, **extra):
        return {"user_id": self.patient_id, **BASE, "allergens": [], "conditions": [], **extra}

    def assert_rejected_before_database(self, method, url, body):
        if method == "PUT":
            body = {**UPDATE, **body}
        with patch("patients.connect") as connect:
            response = self.client.request(method, url, json=body)
        self.assertEqual(response.status_code, 422, response.text)
        connect.assert_not_called()


class CodeValidationTests(ApiTestCase):

    def test_v01_every_documented_code_is_accepted(self):
        for code in ALLERGENS:
            with self.subTest(allergen=code):
                payload = ProfilePayload(**{**BASE, "allergies": "", "allergens": [code]})
                self.assertEqual(payload.allergens, [code])
        for code in CONDITIONS:
            with self.subTest(condition=code):
                payload = ProfilePayload(**{**BASE, "medical_conditions": "", "conditions": [code]})
                self.assertEqual(payload.conditions, [code])

    def test_v02_wrong_spelling_or_wrong_list_is_rejected(self):
        self.as_role("patient")
        cases = [
            ("allergens", "Peanuts"),
            ("allergens", "milk "),
            ("allergens", ""),
            ("allergens", "type_2_diabetes"),
            ("conditions", "High_Cholesterol"),
            ("conditions", "high_cholesterol "),
            ("conditions", ""),
            ("conditions", "peanuts"),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                body = {**BASE, "allergies": "Other", "medical_conditions": "Other", field: [value]}
                self.assert_rejected_before_database("PUT", "/patients/me", body)

    def test_v03_wrong_types_are_rejected(self):
        self.as_role("patient")
        for field, code in (("allergens", "milk"), ("conditions", "high_cholesterol")):
            for value in (code, [None], [1], [code, None], {code: True}):
                with self.subTest(field=field, value=value):
                    self.assert_rejected_before_database("PUT", "/patients/me", {**BASE, field: value})

    def test_v04_null_list_is_treated_as_omitted(self):
        payload = ProfilePayload(**{**BASE, "allergens": None, "conditions": None})
        self.assertIsNone(payload.allergens)
        self.assertIsNone(payload.conditions)


class FreeTextValidationTests(ApiTestCase):

    def test_v05_free_text_length_limit(self):
        self.as_role("patient")
        for field in TEXT_FIELDS:
            with self.subTest(field=field, length=2000):
                payload = ProfilePayload(**{**BASE, field: "a" * 2000})
                self.assertEqual(len(getattr(payload, field)), 2000)
            with self.subTest(field=field, length=2001):
                self.assert_rejected_before_database("PUT", "/patients/me", {**BASE, field: "a" * 2001})

    def test_v06_null_number_or_whitespace_only_text_is_rejected(self):
        self.as_role("patient")
        for field in TEXT_FIELDS:
            for value in (None, 5, "\t", "\n\n", " \r\n\t "):
                with self.subTest(field=field, value=value):
                    self.assert_rejected_before_database("PUT", "/patients/me", {**BASE, field: value})


class WriteRouteTests(ApiTestCase):

    def test_v07_invalid_code_is_rejected_on_every_write_route(self):
        assigned = f"/patients/assigned/{self.patient_id}"
        routes = [
            ("patient", "PUT", "/patients/me", BASE),
            ("dietitian", "POST", assigned, BASE),
            ("dietitian", "PUT", assigned, BASE),
            ("dietitian", "POST", "/patients/accounts", ACCOUNT),
        ]
        for role, method, url, body in routes:
            for field in ("allergens", "conditions"):
                with self.subTest(method=method, url=url, field=field):
                    self.as_role(role)
                    self.assert_rejected_before_database(method, url, {**body, field: ["bogus"]})

    def create_account(self, body):
        """Create an account with the database and email mocked. Returns the profile INSERT call."""
        self.as_role("dietitian")
        patch_connect, cursor = self.mock_db(fetchone={"patient_number": 10})
        with patch_connect, patch("invites.connect", return_value=MagicMock()), \
                patch("mailer.send_invite_email"):
            response = self.client.post("/patients/accounts", json=body)
        self.assertEqual(response.status_code, 201, response.text)
        inserts = [c.args for c in cursor.execute.call_args_list
                   if "INSERT INTO patient_profiles" in c.args[0]]
        self.assertEqual(len(inserts), 1)
        return inserts[0]

    def test_v08_account_creation_stores_the_lists(self):
        _, params = self.create_account({**ACCOUNT, "allergies": "", "medical_conditions": "",
                                         "allergens": ["tree_nuts", "shellfish"],
                                         "conditions": ["type_2_diabetes"]})
        self.assertEqual(params[-2:], (["tree_nuts", "shellfish"], ["type_2_diabetes"]))

    def test_v08_account_creation_without_lists_stores_empty_lists(self):
        sql, params = self.create_account(ACCOUNT)
        self.assertEqual(params[-2:], (None, None))
        # The SQL turns each missing list into an empty one.
        self.assertEqual(sql.count("COALESCE(%s::text[], '{}')"), 2)


class ReadRouteTests(ApiTestCase):

    def test_v09_own_profile_returns_the_lists(self):
        self.as_role("patient")
        patch_connect, _ = self.mock_db(fetchone=self.stored_row(allergens=["tree_nuts"],
                                                                 conditions=["high_cholesterol"]))
        with patch_connect:
            response = self.client.get("/patients/me")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["allergens"], ["tree_nuts"])
        self.assertEqual(response.json()["conditions"], ["high_cholesterol"])

    def test_v09_assigned_list_returns_the_lists(self):
        self.as_role("dietitian")
        row = {**self.stored_row(allergens=["shellfish"], conditions=["high_blood_pressure"]),
               "full_name": "Synthetic Patient", "patient_number": 7}
        patch_connect, _ = self.mock_db(fetchall=[row])
        with patch_connect:
            response = self.client.get("/patients/assigned")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()[0]["allergens"], ["shellfish"])
        self.assertEqual(response.json()[0]["conditions"], ["high_blood_pressure"])


class SchemaConsistencyTests(unittest.TestCase):

    def sql_codes(self, filename, column):
        sql = (BACKEND / filename).read_text(encoding="utf-8")
        lists = re.findall(rf"\b{column} <@ ARRAY\[([^\]]*)\]", sql)
        self.assertEqual(len(lists), 1, f"Expected one {column} constraint in {filename}")
        return set(re.findall(r"'([^']*)'", lists[0]))

    def test_v10_python_codes_match_the_documented_codes(self):
        self.assertEqual(set(get_args(AllergenCode)), set(ALLERGENS))
        self.assertEqual(set(get_args(ConditionCode)), set(CONDITIONS))

    def test_v10_python_codes_match_the_sql_constraints(self):
        allergens = set(get_args(AllergenCode))
        self.assertEqual(self.sql_codes("patient_conditions_schema.sql", "allergens"), allergens)
        self.assertEqual(self.sql_codes("recipes_schema.sql", "allergens"), allergens)
        self.assertEqual(self.sql_codes("patient_conditions_schema.sql", "conditions"),
                         set(get_args(ConditionCode)))


class NoneAgainstStoredListTests(ApiTestCase):
    """V11: "None" sent without a list, while the stored list still has items.

    The mock returns the stored row for every read, including the assignment check.
    """

    CASES = (
        ("allergies", {"allergens": ["peanuts"], "medical_conditions": "None"}),
        ("medical_conditions", {"conditions": ["type_2_diabetes"], "allergies": "None"}),
    )

    def check_rejected(self, role, url):
        self.as_role(role)
        for field, stored in self.CASES:
            with self.subTest(field=field):
                patch_connect, _ = self.mock_db(fetchone=self.stored_row(**stored))
                with patch_connect:
                    response = self.client.put(url, json={**BASE, **UPDATE})
                self.assertEqual(response.status_code, 422,
                                 f'"None" was accepted for {field} while the stored list has items')

    def test_v11_patient_update_is_rejected(self):
        self.check_rejected("patient", "/patients/me")

    def test_v11_dietitian_update_is_rejected(self):
        self.check_rejected("dietitian", f"/patients/assigned/{self.patient_id}")

    def test_v11_control_none_is_accepted_when_stored_lists_are_empty(self):
        for role, url in (("patient", "/patients/me"),
                          ("dietitian", f"/patients/assigned/{self.patient_id}")):
            with self.subTest(url=url):
                self.as_role(role)
                patch_connect, _ = self.mock_db(fetchone=self.stored_row())
                with patch_connect:
                    response = self.client.put(url, json={**BASE, **UPDATE})
                self.assertEqual(response.status_code, 200, response.text)


if __name__ == "__main__":
    unittest.main()
