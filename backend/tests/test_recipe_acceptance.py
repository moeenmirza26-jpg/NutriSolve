"""KAN-98: acceptance tests for recipe nutrients and retrieval (synthetic data only). Database calls are mocked.

Expected behaviour comes from the Recipes section of backend/README.md. Test IDs R01 to R10.
"""

import json
import re
import sys
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import get_args
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from auth import current_user
from recipes import NUTRIENTS, RecipeIn, Unit, router as recipes_router

NOW = datetime(2026, 12, 29, tzinfo=timezone.utc)
LIMITS = {"calories_kcal": 5000, "protein_g": 500, "carbs_g": 500, "fat_g": 500,
          "salt_g": 50, "free_sugars_g": 500, "saturated_fat_g": 500}
INGREDIENT = {"name": "Chickpeas", "amount": 200, "unit": "g", "allergens": []}
NOT_FINITE = (float("nan"), float("inf"), float("-inf"))


def recipe_body(**changes):
    return {"name": "Chana Chaat", "servings": 2, "ingredients": [INGREDIENT], **changes}


def stored_row(recipe_id=None, **extra):
    """A recipes row as psycopg returns it: NUMERIC columns come back as Decimal."""
    return {"id": recipe_id or uuid4(), "name": "Chana Chaat", "servings": 2, "status": "draft",
            **{field: None for field in NUTRIENTS}, "created_at": NOW, "updated_at": NOW, **extra}


def ingredient_row(recipe_id, position, name, amount="1.00"):
    return {"recipe_id": recipe_id, "position": position, "name": name, "amount": Decimal(amount),
            "unit": "g", "allergens": None}


class RecipeApiCase(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(recipes_router)
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.addCleanup(self.client.close)
        self.recipe_id = uuid4()
        self.sign_in("admin")

        connection = MagicMock()
        self.cursor = MagicMock()
        connection.__enter__.return_value = connection
        connection.cursor.return_value.__enter__.return_value = self.cursor
        self.cursor.fetchone.return_value = stored_row(self.recipe_id)
        self.cursor.fetchall.return_value = []
        patcher = patch("recipes.connect", return_value=connection)
        self.connect = patcher.start()
        self.addCleanup(patcher.stop)

    def sign_in(self, role):
        self.app.dependency_overrides[current_user] = lambda: {"id": uuid4(), "role": role}

    def send(self, body, method="POST", url="/recipes"):
        """json.dumps writes NaN, Infinity, NUL and lone surrogates, which a careless client could send."""
        self.connect.reset_mock()
        self.cursor.execute.reset_mock()
        return self.client.request(method, url, content=json.dumps(body),
                                   headers={"content-type": "application/json"})

    def assert_rejected(self, body, method="POST", url="/recipes"):
        response = self.send(body, method, url)
        self.assertEqual(response.status_code, 422, response.text[:300])
        self.connect.assert_not_called()

    def recipe_params(self):
        """Values sent with the first statement: the recipe insert."""
        return self.cursor.execute.call_args_list[0].args[1]


class NutrientRuleTests(RecipeApiCase):
    def test_r01_zero_and_maximum_are_accepted_for_every_nutrient(self):
        for field, maximum in LIMITS.items():
            for value in (0, maximum):
                with self.subTest(field=field, value=value):
                    response = self.send(recipe_body(**{field: value}))
                    self.assertEqual(response.status_code, 201, response.text[:300])
                    # Parameters are: id, name, servings, then the nutrients in NUTRIENTS order.
                    self.assertEqual(self.recipe_params()[3 + NUTRIENTS.index(field)], value)

    def test_r02_out_of_range_and_three_decimals_are_rejected_for_every_nutrient(self):
        for field, maximum in LIMITS.items():
            for value in (-0.01, maximum + 0.01, 1.234):
                with self.subTest(field=field, value=value):
                    self.assert_rejected(recipe_body(**{field: value}))

    def test_r03_nan_and_infinity_are_rejected_in_every_nutrient_and_in_amount(self):
        for value in NOT_FINITE:
            for field in LIMITS:
                with self.subTest(field=field, value=value):
                    self.assert_rejected(recipe_body(**{field: value}))
            with self.subTest(field="amount", value=value):
                self.assert_rejected(recipe_body(ingredients=[{**INGREDIENT, "amount": value}]))

    def test_r04_nan_and_infinity_are_rejected_in_other_fields(self):
        no_servings = recipe_body(calories_kcal=float("nan"))
        del no_servings["servings"]
        cases = {"calories_kcal NaN with servings missing": no_servings}
        for value in NOT_FINITE:
            cases.update({
                f"servings {value}": recipe_body(servings=value),
                f"recipe name {value}": recipe_body(name=value),
                f"ingredient name {value}": recipe_body(ingredients=[{**INGREDIENT, "name": value}]),
                f"unit {value}": recipe_body(ingredients=[{**INGREDIENT, "unit": value}]),
                f"allergen {value}": recipe_body(ingredients=[{**INGREDIENT, "allergens": [value]}]),
                f"unknown field {value}": recipe_body(extra=value),
            })
        for label, body in cases.items():
            with self.subTest(case=label):
                self.assert_rejected(body)


class TextRuleTests(RecipeApiCase):
    def test_r05_characters_the_database_cannot_store_are_rejected(self):
        routes = (("POST", "/recipes"), ("PUT", f"/recipes/{self.recipe_id}"))
        for label, character in (("NUL", "\x00"), ("lone surrogate", "\ud800")):
            text = f"Da{character}l"
            bodies = {"recipe name": recipe_body(name=text),
                      "ingredient name": recipe_body(ingredients=[{**INGREDIENT, "name": text}])}
            for field, body in bodies.items():
                for method, url in routes:
                    with self.subTest(character=label, field=field, method=method):
                        self.assert_rejected(body, method, url)

    def test_r06_ingredient_name_is_trimmed_collapsed_and_1_to_80_characters(self):
        self.assert_rejected(recipe_body(ingredients=[{**INGREDIENT, "name": "   "}]))
        self.assert_rejected(recipe_body(ingredients=[{**INGREDIENT, "name": "x" * 81}]))
        for sent, saved in (("x" * 80, "x" * 80), ("  Red   lentils ", "Red lentils")):
            with self.subTest(name=sent):
                response = self.send(recipe_body(ingredients=[{**INGREDIENT, "name": sent}]))
                self.assertEqual(response.status_code, 201, response.text[:300])
                self.assertEqual(response.json()["ingredients"][0]["name"], saved)


class RetrievalTests(RecipeApiCase):
    def assert_nutrients(self, recipe):
        self.assertIsInstance(recipe["calories_kcal"], float)
        self.assertEqual(recipe["calories_kcal"], 0)
        self.assertEqual(recipe["protein_g"], 12.5)
        self.assertEqual(recipe["salt_g"], 0.01)
        for field in ("carbs_g", "fat_g", "free_sugars_g", "saturated_fat_g"):
            self.assertIn(field, recipe)
            self.assertIsNone(recipe[field], field)
        self.assertEqual([item["amount"] for item in recipe["ingredients"]], [0.01, 10000])

    def test_r07_stored_decimals_zero_and_null_are_returned_correctly(self):
        self.sign_in("dietitian")
        row = stored_row(self.recipe_id, calories_kcal=Decimal("0.00"), protein_g=Decimal("12.50"),
                         salt_g=Decimal("0.01"))
        items = [ingredient_row(self.recipe_id, 0, "Salt", "0.01"),
                 ingredient_row(self.recipe_id, 1, "Water", "10000.00")]

        self.cursor.fetchone.return_value = row
        self.cursor.fetchall.return_value = items
        one = self.client.get(f"/recipes/{self.recipe_id}")
        self.assertEqual(one.status_code, 200, one.text[:300])
        self.assert_nutrients(one.json())

        self.cursor.fetchall.side_effect = [[row], items]
        many = self.client.get("/recipes")
        self.assertEqual(many.status_code, 200, many.text[:300])
        self.assert_nutrients(many.json()[0])

    def test_r08_list_gives_each_recipe_only_its_own_ingredients(self):
        first, second, empty = uuid4(), uuid4(), uuid4()
        rows = [stored_row(first, name="Aloo"), stored_row(second, name="Biryani"), stored_row(empty, name="Chai")]
        items = [ingredient_row(second, 0, "Rice"), ingredient_row(second, 1, "Chicken"),
                 ingredient_row(first, 0, "Potato"), ingredient_row(first, 1, "Cumin")]
        self.cursor.fetchall.side_effect = [rows, items]

        response = self.client.get("/recipes")

        self.assertEqual(response.status_code, 200, response.text[:300])
        self.assertEqual([(r["name"], [i["name"] for i in r["ingredients"]]) for r in response.json()],
                         [("Aloo", ["Potato", "Cumin"]), ("Biryani", ["Rice", "Chicken"]), ("Chai", [])])
        sql, params = self.cursor.execute.call_args_list[1].args
        self.assertIn("ORDER BY recipe_id, position", sql)
        self.assertEqual(params, ([first, second, empty],))

    def test_r09_bad_id_is_422_and_signed_out_is_401(self):
        url = f"/recipes/{self.recipe_id}"
        self.assertEqual(self.client.get("/recipes/not-a-uuid").status_code, 422)
        self.assertEqual(self.send(recipe_body(), "PUT", "/recipes/not-a-uuid").status_code, 422)
        self.app.dependency_overrides.clear()
        self.assertEqual(self.client.get(url).status_code, 401)
        self.assertEqual(self.send(recipe_body(), "PUT", url).status_code, 401)
        self.connect.assert_not_called()


class ConsistencyTests(unittest.TestCase):
    """R10: the documented limits and units are the same in Python, SQL and the README."""

    def setUp(self):
        self.sql = (BACKEND / "recipes_schema.sql").read_text(encoding="utf-8")
        readme = (BACKEND / "README.md").read_text(encoding="utf-8")
        self.readme = readme.split("## Recipes")[1].split("## Patient sign-in invites")[0]

    def test_r10_nutrient_limits_match(self):
        python, sql, readme = {}, {}, {}
        for field in NUTRIENTS:
            bounds = {type(m).__name__: m for m in RecipeIn.model_fields[field].metadata}
            python[field] = (bounds["Ge"].ge, bounds["Le"].le)
            found = re.search(rf"\b{field} >= (\d+) AND {field} <= (\d+)", self.sql)
            sql[field] = (int(found[1]), int(found[2])) if found else None
        for line in self.readme.splitlines():
            found = re.search(r"\| per serving, (\d+) to (\d+)", line)
            if found:
                for field in re.findall(r"`(\w+)`", line):
                    readme[field] = (int(found[1]), int(found[2]))
        documented = {field: (0, maximum) for field, maximum in LIMITS.items()}
        self.assertEqual(python, documented)
        self.assertEqual(sql, documented)
        self.assertEqual(readme, documented)

    def test_r10_units_match(self):
        self.assertEqual(get_args(Unit), ("g", "ml", "piece"))
        self.assertIn("unit IN ('g', 'ml', 'piece')", self.sql)
        self.assertIn("`g` (grams), `ml` (millilitres) or `piece`", self.readme)


if __name__ == "__main__":
    unittest.main()
