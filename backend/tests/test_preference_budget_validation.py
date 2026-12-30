"""KAN-94: validation of food preferences and daily budget (synthetic data only).

Every database connection is mocked. An unmocked call fails the test.
The expected 422 in P03 and P09 is the tester's choice, to be confirmed with the team.
"""

import json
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

import patients
from auth import current_user
from patients import router as patients_router

GOOD = {"diet_type": "vegetarian", "liked_foods": ["Dal"], "disliked_foods": ["Karela"], "daily_budget_pkr": 1500,
        "expected_updated_at": None}
ROLES = ("patient", "dietitian")


class PreferenceValidationCase(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(patients_router)
        # A server error comes back as a 500 response, so it is reported as a wrong status.
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.user_id = uuid4()
        self.patient_id = uuid4()
        guard = patch("patients.connect", side_effect=AssertionError("test made an unmocked database call"))
        self.connect = guard.start()
        self.addCleanup(guard.stop)

    def as_user(self, role):
        self.app.dependency_overrides[current_user] = lambda: {"id": self.user_id, "role": role}

    def path(self, role):
        if role == "patient":
            return "/patients/me/preferences"
        return f"/patients/assigned/{self.patient_id}/preferences"

    def send(self, content, role):
        self.as_user(role)
        return self.client.put(self.path(role), content=content, headers={"Content-Type": "application/json"})

    def body(self, **changes):
        # json.dumps escapes non-ASCII, so a lone surrogate can be sent as a client would send it.
        return json.dumps({**GOOD, **changes})

    def assert_rejected(self, content, role="patient"):
        """422, and the database is not touched."""
        self.connect.reset_mock()
        response = self.send(content, role)
        self.assertEqual(response.status_code, 422, response.text[:300])
        self.connect.assert_not_called()

    def assert_saved(self, content, role="patient"):
        """200. Returns the four values sent to the database: diet, liked, disliked, budget."""
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = {"patient_id": self.patient_id}
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        with patch("patients.connect", return_value=connection):
            response = self.send(content, role)
        self.assertEqual(response.status_code, 200, response.text[:300])
        sent = cursor.execute.call_args.args[1]
        return tuple(sent[name] for name in ("diet_type", "liked_foods", "disliked_foods", "daily_budget_pkr"))


class BudgetTests(PreferenceValidationCase):

    def test_p01_values_that_are_not_a_whole_number_in_range_are_rejected(self):
        for value in (1500.5, "1,500", "", True, 0, -1, 10 ** 30):
            with self.subTest(value=value):
                self.assert_rejected(self.body(daily_budget_pkr=value))

    def test_p02_numeric_text_and_whole_float_are_stored_as_an_integer(self):
        for value in ("1500", 1500.0):
            with self.subTest(value=value):
                budget = self.assert_saved(self.body(daily_budget_pkr=value))[3]
                self.assertIs(type(budget), int)
                self.assertEqual(budget, 1500)

    def test_p03_nan_and_infinity_are_rejected(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self.assert_rejected(self.body(daily_budget_pkr=value))


class TypeTests(PreferenceValidationCase):

    def test_p04_diet_type_must_match_a_code_exactly(self):
        for value in ("", "Vegetarian", "vegetarian "):
            with self.subTest(value=value):
                self.assert_rejected(self.body(diet_type=value))

    def test_p05_wrong_types_and_bodies_are_rejected(self):
        cases = {
            "liked is a string": self.body(liked_foods="Dal"),
            "disliked is a string": self.body(disliked_foods="Karela"),
            "number as an item": self.body(liked_foods=[1]),
            "null as an item": self.body(disliked_foods=[None]),
            "body is a list": "[]",
            "body is broken JSON": "{",
        }
        for name, content in cases.items():
            with self.subTest(case=name):
                self.assert_rejected(content)


class FoodListTests(PreferenceValidationCase):

    def test_p06_disliked_foods_has_the_same_limits_as_liked_foods(self):
        foods = [f"food {i}" for i in range(31)]
        self.assert_saved(self.body(disliked_foods=foods[:30]))
        self.assert_saved(self.body(disliked_foods=["a" * 50]))
        for name, items in (("31 items", foods), ("51 characters", ["a" * 51])):
            with self.subTest(case=name):
                self.assert_rejected(self.body(disliked_foods=items))

    def test_p07_limits_apply_after_cleaning(self):
        for field, position in (("liked_foods", 1), ("disliked_foods", 2)):
            with self.subTest(field=field, case="31 copies of one food"):
                stored = self.assert_saved(self.body(**{field: ["Rice"] * 31}))
                self.assertEqual(stored[position], ["Rice"])
            with self.subTest(field=field, case="50 characters with outer spaces"):
                stored = self.assert_saved(self.body(**{field: ["  " + "a" * 50 + "  "]}))
                self.assertEqual(stored[position], ["a" * 50])

    def test_p08_cleaned_values_are_sent_to_the_database(self):
        urdu = "\u062f\u0627\u0644"
        stored = self.assert_saved(self.body(liked_foods=["  Chicken  Karahi ", "chicken karahi", urdu],
                                             disliked_foods=[" Karela", "KARELA "]))
        self.assertEqual(stored[1], ["Chicken  Karahi", urdu])  # first spelling, outer spaces trimmed
        self.assertEqual(stored[2], ["Karela"])

    def test_p09_characters_the_database_cannot_store_are_rejected(self):
        for name, food in (("NUL", "Da\x00l"), ("lone surrogate", "Da\ud800l")):
            for field in ("liked_foods", "disliked_foods"):
                with self.subTest(character=name, field=field):
                    self.assert_rejected(self.body(**{field: [food]}))


class BothWriteRouteTests(PreferenceValidationCase):

    def test_p10_dietitian_route_rejects_the_same_input(self):
        cases = {
            "budget below range": {"daily_budget_pkr": 199},
            "budget above range": {"daily_budget_pkr": 10001},
            "unknown diet": {"diet_type": "keto"},
            "blank food": {"liked_foods": ["   "]},
            "food too long": {"disliked_foods": ["a" * 51]},
            "too many foods": {"liked_foods": [f"food {i}" for i in range(31)]},
            "food in both lists": {"liked_foods": ["Rice"], "disliked_foods": [" rice "]},
            "unknown field": {"favourite_colour": "blue"},
        }
        for name, changes in cases.items():
            with self.subTest(case=name):
                self.assert_rejected(self.body(**changes), role="dietitian")

    def test_p10_both_write_routes_store_the_same_cleaned_values(self):
        content = self.body(liked_foods=[" Dal ", "dal"], daily_budget_pkr="900")
        for role in ROLES:
            with self.subTest(role=role):
                # The mocked fetchone also answers the dietitian's assignment check.
                self.assertEqual(self.assert_saved(content, role=role), ("vegetarian", ["Dal"], ["Karela"], 900))


class ConsistencyTests(unittest.TestCase):

    def setUp(self):
        self.sql = (BACKEND / "patient_preferences_schema.sql").read_text(encoding="utf-8")
        readme = (BACKEND / "README.md").read_text(encoding="utf-8")
        self.readme = readme.split("## Food preferences and daily budget")[1].split("\n## ")[0]

    def test_p11_diet_codes_match_python_sql_and_readme(self):
        python_codes = set(get_args(patients.DietCode))
        sql_list = re.search(r"diet_type IN \(([^)]*)\)", self.sql).group(1)
        readme_row = re.search(r"^\| `diet_type` \|.*$", self.readme, re.MULTILINE).group(0)
        readme_codes = set(re.findall(r"`([a-z_]+)`", readme_row)) - {"diet_type", "null"}
        self.assertEqual(set(re.findall(r"'([a-z_]+)'", sql_list)), python_codes)
        self.assertEqual(readme_codes, python_codes)

    def test_p11_budget_range_matches_python_sql_and_readme(self):
        schema = patients.FoodPreferencesPayload.model_json_schema()["properties"]["daily_budget_pkr"]["anyOf"][0]
        python_range = (schema["minimum"], schema["maximum"])
        sql_range = re.search(r"daily_budget_pkr BETWEEN (\d+) AND (\d+)", self.sql).groups()
        readme_range = re.search(r"From (\d+) to (\d+)", self.readme).groups()
        self.assertEqual(tuple(map(int, sql_range)), python_range)
        self.assertEqual(tuple(map(int, readme_range)), python_range)


if __name__ == "__main__":
    unittest.main()
