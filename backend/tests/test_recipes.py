"""KAN-96: recipe management API (synthetic data only). Database calls are mocked."""

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg.errors import UniqueViolation
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import recipes
from auth import current_user
from recipes import RecipeIn, router as recipes_router

NOW = datetime(2026, 12, 27, tzinfo=timezone.utc)
INGREDIENT = {"name": "Chickpeas", "amount": 200, "unit": "g", "allergens": ["wheat"]}
GOOD = {"name": "Chana Chaat", "servings": 2, "calories_kcal": 320, "protein_g": 12.5, "carbs_g": 48,
        "fat_g": 9, "salt_g": 1.2, "free_sugars_g": 4, "saturated_fat_g": 1.5,
        "ingredients": [INGREDIENT, {"name": "Lemon juice", "amount": 30, "unit": "ml", "allergens": []}]}


def recipe_body(**changes):
    return {**GOOD, **changes}


def stored_row(recipe_id, **extra):
    return {"id": recipe_id, "name": "Chana Chaat", "servings": 2, "status": "draft",
            "calories_kcal": 320, "protein_g": 12.5, "carbs_g": 48, "fat_g": 9, "salt_g": 1.2,
            "free_sugars_g": 4, "saturated_fat_g": 1.5, "created_at": NOW, "updated_at": NOW, **extra}


class RecipeRuleTests(unittest.TestCase):
    """The payload rules, checked without a database."""

    def test_name_spaces_are_collapsed_and_blank_names_rejected(self):
        self.assertEqual(RecipeIn(**recipe_body(name="  Chana   Chaat ")).name, "Chana Chaat")
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(name="   "))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(name="x" * 121))

    def test_servings_range(self):
        for bad in (0, 51):
            with self.subTest(servings=bad), self.assertRaises(ValidationError):
                RecipeIn(**recipe_body(servings=bad))
        RecipeIn(**recipe_body(servings=50))

    def test_ingredient_count_is_1_to_50(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(ingredients=[]))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(ingredients=[INGREDIENT] * 51))
        RecipeIn(**recipe_body(ingredients=[INGREDIENT] * 50))

    def test_amount_must_be_above_zero_and_at_most_10000(self):
        for bad in (0, -5, 10001):
            with self.subTest(amount=bad), self.assertRaises(ValidationError):
                RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "amount": bad}]))

    def test_units_are_g_ml_and_piece_only(self):
        for unit in ("g", "ml", "piece"):
            RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "unit": unit}]))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "unit": "cup"}]))

    def test_allergen_codes_are_checked_and_duplicates_removed(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "allergens": ["gluten"]}]))
        payload = RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "allergens": ["milk", "milk", "eggs"]}]))
        self.assertEqual(payload.ingredients[0].allergens, ["milk", "eggs"])

    def test_null_allergens_stay_unchecked_and_empty_list_stays_checked(self):
        unchecked = RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "allergens": None}]))
        checked_none = RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "allergens": []}]))
        self.assertIsNone(unchecked.ingredients[0].allergens)
        self.assertEqual(checked_none.ingredients[0].allergens, [])

    def test_nutrient_upper_limits(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(calories_kcal=5001))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(salt_g=50.01))
        RecipeIn(**recipe_body(calories_kcal=5000, salt_g=50))

    def test_negative_nutrient_rejected_and_missing_is_none_not_zero(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(fat_g=-1))
        payload = RecipeIn(**recipe_body(calories_kcal=None, fat_g=None))
        self.assertIsNone(payload.calories_kcal)
        self.assertIsNone(payload.fat_g)

    def test_more_than_two_decimals_rejected(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(protein_g=1.234))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(ingredients=[{**INGREDIENT, "amount": 1.005}]))

    def test_status_cannot_be_set_and_unknown_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(status="approved"))
        with self.assertRaises(ValidationError):
            RecipeIn(**recipe_body(favourite="yes"))


class RecipeEndpointTests(unittest.TestCase):
    """Routes with the database mocked: roles, status codes, and what is sent to SQL."""

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(recipes_router)
        self.client = TestClient(self.app)
        self.recipe_id = uuid4()
        guard = patch("recipes.connect", side_effect=AssertionError("test made an unmocked database call"))
        guard.start()
        self.addCleanup(guard.stop)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def as_role(self, role):
        self.app.dependency_overrides[current_user] = lambda: {"id": uuid4(), "role": role}

    def db(self, fetchone=(), fetchall=()):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.side_effect = list(fetchone)
        cursor.fetchall.side_effect = list(fetchall)
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        return patch("recipes.connect", return_value=connection), cursor

    # --- roles ---------------------------------------------------------------

    def test_patient_is_refused_everywhere(self):
        self.as_role("patient")
        self.assertEqual(self.client.post("/recipes", json=recipe_body()).status_code, 403)
        self.assertEqual(self.client.put(f"/recipes/{self.recipe_id}", json=recipe_body()).status_code, 403)
        self.assertEqual(self.client.get("/recipes").status_code, 403)
        self.assertEqual(self.client.get(f"/recipes/{self.recipe_id}").status_code, 403)

    def test_dietitian_can_read_but_not_write(self):
        self.as_role("dietitian")
        self.assertEqual(self.client.post("/recipes", json=recipe_body()).status_code, 403)
        self.assertEqual(self.client.put(f"/recipes/{self.recipe_id}", json=recipe_body()).status_code, 403)
        patch_connect, _ = self.db(fetchall=[[]])
        with patch_connect:
            self.assertEqual(self.client.get("/recipes").status_code, 200)

    def test_signed_out_is_refused(self):
        self.assertIn(self.client.get("/recipes").status_code, (401, 403))
        self.assertIn(self.client.post("/recipes", json=recipe_body()).status_code, (401, 403))

    # --- create -------------------------------------------------------------

    def test_admin_creates_a_draft_with_positions_from_list_order(self):
        self.as_role("admin")
        patch_connect, cursor = self.db(fetchone=[stored_row(self.recipe_id)])
        with patch_connect:
            response = self.client.post("/recipes", json=recipe_body())
        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["status"], "draft")
        self.assertEqual([i["position"] for i in body["ingredients"]], [0, 1])
        self.assertEqual(body["ingredients"][0]["allergens"], ["wheat"])
        self.assertEqual(body["ingredients"][1]["allergens"], [])
        insert_calls = [c.args[1] for c in cursor.execute.call_args_list if "recipe_ingredients" in c.args[0]]
        self.assertEqual([call[2] for call in insert_calls], [0, 1])  # positions written by the server

    def test_unknown_nutrients_and_unchecked_allergens_come_back_null(self):
        self.as_role("admin")
        row = stored_row(self.recipe_id, calories_kcal=None, fat_g=None)
        patch_connect, _ = self.db(fetchone=[row])
        body = recipe_body(calories_kcal=None, fat_g=None, ingredients=[{**INGREDIENT, "allergens": None}])
        with patch_connect:
            response = self.client.post("/recipes", json=body)
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["calories_kcal"])
        self.assertIsNone(response.json()["fat_g"])
        self.assertIsNone(response.json()["ingredients"][0]["allergens"])

    def test_duplicate_name_is_409(self):
        self.as_role("admin")
        connection = MagicMock()
        cursor = MagicMock()
        cursor.execute.side_effect = UniqueViolation("duplicate")
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        with patch("recipes.connect", return_value=connection):
            response = self.client.post("/recipes", json=recipe_body())
        self.assertEqual(response.status_code, 409)

    def test_invalid_body_is_422_before_any_database_call(self):
        self.as_role("admin")
        self.assertEqual(self.client.post("/recipes", json=recipe_body(servings=0)).status_code, 422)
        self.assertEqual(self.client.post("/recipes", json=recipe_body(ingredients=[])).status_code, 422)

    def test_nan_and_infinity_are_rejected_in_the_api(self):
        self.as_role("admin")
        headers = {"content-type": "application/json"}
        nan_body = b'{"name":"Bad","servings":1,"calories_kcal":NaN,"ingredients":[{"name":"Rice","amount":1,"unit":"g"}]}'
        inf_body = b'{"name":"Bad","servings":1,"ingredients":[{"name":"Rice","amount":Infinity,"unit":"g"}]}'
        self.assertEqual(self.client.post("/recipes", content=nan_body, headers=headers).status_code, 422)
        self.assertEqual(self.client.post("/recipes", content=inf_body, headers=headers).status_code, 422)

    # --- replace ------------------------------------------------------------

    def test_replace_sets_status_back_to_draft_and_rewrites_ingredients(self):
        self.as_role("admin")
        patch_connect, cursor = self.db(fetchone=[stored_row(self.recipe_id, status="draft")])
        with patch_connect:
            response = self.client.put(f"/recipes/{self.recipe_id}", json=recipe_body())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "draft")
        self.assertIn("status='draft'", cursor.execute.call_args_list[0].args[0].replace(" ", "").replace("\n", ""))
        executed = [c.args[0] for c in cursor.execute.call_args_list]
        self.assertTrue(any(sql.startswith("DELETE FROM recipe_ingredients") for sql in executed))

    def test_replace_missing_recipe_is_404(self):
        self.as_role("admin")
        patch_connect, _ = self.db(fetchone=[None])
        with patch_connect:
            self.assertEqual(self.client.put(f"/recipes/{self.recipe_id}", json=recipe_body()).status_code, 404)

    def test_replace_duplicate_name_is_409(self):
        self.as_role("admin")
        connection = MagicMock()
        cursor = MagicMock()
        cursor.execute.side_effect = UniqueViolation("duplicate")
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = cursor
        with patch("recipes.connect", return_value=connection):
            self.assertEqual(self.client.put(f"/recipes/{self.recipe_id}", json=recipe_body()).status_code, 409)

    # --- read ----------------------------------------------------------------

    def test_get_one_returns_ingredients_in_position_order(self):
        self.as_role("dietitian")
        ingredient_rows = [{"recipe_id": self.recipe_id, "position": 0, "name": "Chickpeas", "amount": 200,
                            "unit": "g", "allergens": None}]
        patch_connect, _ = self.db(fetchone=[stored_row(self.recipe_id)], fetchall=[ingredient_rows])
        with patch_connect:
            response = self.client.get(f"/recipes/{self.recipe_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ingredients"][0]["position"], 0)
        self.assertIsNone(response.json()["ingredients"][0]["allergens"])

    def test_get_one_missing_is_404(self):
        self.as_role("admin")
        patch_connect, _ = self.db(fetchone=[None])
        with patch_connect:
            self.assertEqual(self.client.get(f"/recipes/{self.recipe_id}").status_code, 404)

    def test_list_is_ordered_by_name_then_id_with_limit_and_offset(self):
        self.as_role("admin")
        patch_connect, cursor = self.db(fetchall=[[stored_row(self.recipe_id)], []])
        with patch_connect:
            response = self.client.get("/recipes?limit=10&offset=20")
        self.assertEqual(response.status_code, 200)
        first_sql, first_params = cursor.execute.call_args_list[0].args
        self.assertIn("ORDER BY name, id", first_sql)
        self.assertEqual(first_params, (10, 20))
        self.assertEqual(response.json()[0]["ingredients"], [])

    def test_list_limit_and_offset_bounds(self):
        self.as_role("admin")
        self.assertEqual(self.client.get("/recipes?limit=0").status_code, 422)
        self.assertEqual(self.client.get("/recipes?limit=101").status_code, 422)
        self.assertEqual(self.client.get("/recipes?offset=-1").status_code, 422)

    def test_recipe_routes_are_in_the_real_app(self):
        from main import app
        paths = app.openapi()["paths"]
        self.assertIn("/recipes", paths)
        self.assertIn("/recipes/{recipe_id}", paths)

if __name__ == "__main__":
    unittest.main()
