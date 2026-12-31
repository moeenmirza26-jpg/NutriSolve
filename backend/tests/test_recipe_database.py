"""KAN-98: recipe storage and retrieval against a real PostgreSQL (synthetic data only). Test IDs D01 to D10.

THESE TESTS WRITE TO AND EMPTY THE RECIPE TABLES. They are skipped unless NUTRISOLVE_TEST_DATABASE_URL
names a database called nutrisolve_kan98_test on this computer. DATABASE_URL and backend/.env are not used.
Sign-in is overridden, so only the recipe tables are needed.
"""

import os
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict
from psycopg.errors import CheckViolation, NumericValueOutOfRange, UniqueViolation

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import recipes
from auth import current_user

TEST_DATABASE_URL = os.environ.get("NUTRISOLVE_TEST_DATABASE_URL", "")
TEST_DATABASE_NAME = "nutrisolve_kan98_test"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
NUTRIENT_VALUES = {"calories_kcal": 320.25, "protein_g": 12.5, "carbs_g": 0, "fat_g": None,
                   "salt_g": 0.01, "free_sugars_g": 500, "saturated_fat_g": None}
INGREDIENTS = [
    {"name": "Yoghurt", "amount": 0.01, "unit": "g", "allergens": ["milk"]},
    {"name": "Chickpeas", "amount": 10000, "unit": "g", "allergens": []},
    {"name": "Egg", "amount": 1.5, "unit": "piece", "allergens": None},
    {"name": "Apple juice", "amount": 30, "unit": "ml", "allergens": ["sesame", "wheat"]},
]


def is_throwaway_database(url: str) -> bool:
    if not url:
        return False
    info = conninfo_to_dict(url)
    return (info.get("host") in LOCAL_HOSTS and info.get("hostaddr", "127.0.0.1") in LOCAL_HOSTS
            and info.get("dbname") == TEST_DATABASE_NAME)


def connect_to_test_database():
    return psycopg.connect(TEST_DATABASE_URL, connect_timeout=3)


def apply_schema() -> None:
    with connect_to_test_database() as conn:
        conn.execute((BACKEND / "recipes_schema.sql").read_text(encoding="utf-8"))


def recipe_body(**changes):
    return {"name": "Chana Chaat", "servings": 2, **NUTRIENT_VALUES, "ingredients": INGREDIENTS, **changes}


@unittest.skipUnless(is_throwaway_database(TEST_DATABASE_URL),
                     "NUTRISOLVE_TEST_DATABASE_URL does not name the local throwaway database")
class RecipeDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        apply_schema()

    def setUp(self):
        self.query("TRUNCATE recipes CASCADE")
        patcher = patch("recipes.connect", connect_to_test_database)
        patcher.start()
        self.addCleanup(patcher.stop)
        app = FastAPI()
        app.include_router(recipes.router)
        app.dependency_overrides[current_user] = lambda: {"id": uuid4(), "role": "admin"}
        self.client = TestClient(app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)

    def query(self, sql, params=None):
        with connect_to_test_database() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall() if cur.description else []

    def create(self, **changes):
        response = self.client.post("/recipes", json=recipe_body(**changes))
        self.assertEqual(response.status_code, 201, response.text[:300])
        return response.json()

    def read(self, recipe_id):
        response = self.client.get(f"/recipes/{recipe_id}")
        self.assertEqual(response.status_code, 200, response.text[:300])
        return response.json()

    def listed(self, query=""):
        response = self.client.get(f"/recipes{query}")
        self.assertEqual(response.status_code, 200, response.text[:300])
        return response.json()

    def assert_saved_as_sent(self, recipe):
        for field, value in NUTRIENT_VALUES.items():
            self.assertEqual(recipe[field], value, field)
        self.assertEqual([{key: item[key] for key in ("name", "amount", "unit", "allergens")}
                          for item in recipe["ingredients"]], INGREDIENTS)

    def test_d01_saved_nutrients_amounts_and_allergens_are_read_back(self):
        created = self.create()
        self.assert_saved_as_sent(created)
        self.assert_saved_as_sent(self.read(created["id"]))
        self.assert_saved_as_sent(self.listed()[0])

    def test_d02_ingredients_come_back_in_the_order_sent(self):
        created = self.create()
        names = [item["name"] for item in INGREDIENTS]
        for recipe in (self.read(created["id"]), self.listed()[0]):
            self.assertEqual([item["name"] for item in recipe["ingredients"]], names)
            self.assertEqual([item["position"] for item in recipe["ingredients"]], [0, 1, 2, 3])

    def test_d03_replace_removes_old_ingredients_and_returns_to_draft(self):
        created = self.create()
        self.query("UPDATE recipes SET status='approved' WHERE id=%s", (created["id"],))
        new_item = {"name": "Potato", "amount": 100, "unit": "g", "allergens": None}

        response = self.client.put(f"/recipes/{created['id']}",
                                   json=recipe_body(calories_kcal=None, ingredients=[new_item]))

        self.assertEqual(response.status_code, 200, response.text[:300])
        after = self.read(created["id"])
        self.assertEqual(after["status"], "draft")
        self.assertIsNone(after["calories_kcal"])
        self.assertEqual([item["name"] for item in after["ingredients"]], ["Potato"])
        self.assertEqual(self.query("SELECT count(*) FROM recipe_ingredients"), [(1,)])
        self.assertEqual(after["created_at"], created["created_at"])
        self.assertGreater(datetime.fromisoformat(after["updated_at"]),
                           datetime.fromisoformat(created["updated_at"]))

    def test_d04_same_name_in_other_capitals_is_409(self):
        self.create()
        other = self.create(name="Daal")
        self.assertEqual(self.client.post("/recipes", json=recipe_body(name="CHANA chaat")).status_code, 409)
        self.assertEqual(self.client.put(f"/recipes/{other['id']}",
                                         json=recipe_body(name="chana CHAAT")).status_code, 409)
        self.assertEqual(self.read(other["id"])["name"], "Daal")
        self.assertEqual(self.query("SELECT count(*) FROM recipes"), [(2,)])

    def test_d05_replace_that_fails_partway_changes_nothing(self):
        created = self.create()
        real_write = recipes._write_ingredients

        def write_one_then_fail(cur, recipe_id, items):
            real_write(cur, recipe_id, items[:1])
            raise RuntimeError("simulated failure after the first ingredient")

        with patch("recipes._write_ingredients", write_one_then_fail):
            response = self.client.put(f"/recipes/{created['id']}",
                                       json=recipe_body(name="Changed", calories_kcal=1,
                                                        ingredients=[INGREDIENTS[2], INGREDIENTS[3]]))

        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.read(created["id"]), created)

    def test_d06_list_is_sorted_by_name_and_pages_do_not_repeat_or_skip(self):
        for name in ("Daal", "Biryani", "Egg curry", "Aloo", "Chana"):
            self.create(name=name)
        expected = ["Aloo", "Biryani", "Chana", "Daal", "Egg curry"]
        self.assertEqual([r["name"] for r in self.listed()], expected)
        paged = [r["name"] for offset in (0, 2, 4) for r in self.listed(f"?limit=2&offset={offset}")]
        self.assertEqual(paged, expected)
        self.assertEqual(self.listed("?limit=2&offset=6"), [])

    def test_d07_constraints_refuse_bad_values_written_directly(self):
        recipe_id = self.create()["id"]
        refused = (CheckViolation, NumericValueOutOfRange)  # Infinity does not fit NUMERIC(10,2) at all
        bad = [("calories_kcal", "5000.01"), ("protein_g", "-0.01"), ("carbs_g", "500.01"), ("fat_g", "NaN"),
               ("salt_g", "50.01"), ("free_sugars_g", "Infinity"), ("saturated_fat_g", "-Infinity"),
               ("servings", "0"), ("status", "published"), ("name", " padded ")]
        for column, value in bad:
            with self.subTest(table="recipes", column=column, value=value), self.assertRaises(refused):
                self.query(f"UPDATE recipes SET {column}=%s WHERE id=%s", (value, recipe_id))
        bad = [("amount", "0"), ("amount", "NaN"), ("amount", "10000.01"), ("unit", "cup"),
               ("allergens", "{gluten}"), ("name", ""), ("position", "-1")]
        for column, value in bad:
            with self.subTest(table="recipe_ingredients", column=column, value=value), self.assertRaises(refused):
                self.query(f"UPDATE recipe_ingredients SET {column}=%s WHERE recipe_id=%s AND position=0",
                           (value, recipe_id))
        with self.assertRaises(UniqueViolation):
            self.query("UPDATE recipe_ingredients SET position=1 WHERE recipe_id=%s AND position=0", (recipe_id,))

    def test_d08_schema_script_can_run_again_without_losing_data(self):
        created = self.create()
        apply_schema()
        apply_schema()
        self.assertEqual(self.read(created["id"]), created)

    def test_d09_very_large_offset_does_not_give_a_server_error(self):
        self.create()
        response = self.client.get("/recipes?offset=99999999999999999999")
        self.assertIn(response.status_code, (200, 422), response.text[:300])
        if response.status_code == 200:
            self.assertEqual(response.json(), [])

    def test_d10_nul_character_in_a_name_is_422_and_nothing_is_saved(self):
        bodies = {"recipe name": recipe_body(name="Da\x00l"),
                  "ingredient name": recipe_body(ingredients=[{**INGREDIENTS[0], "name": "Da\x00l"}])}
        for field, body in bodies.items():
            with self.subTest(field=field):
                response = self.client.post("/recipes", json=body)
                self.assertEqual(response.status_code, 422, response.text[:300])
                self.assertEqual(self.query("SELECT count(*) FROM recipes"), [(0,)])


if __name__ == "__main__":
    unittest.main()
