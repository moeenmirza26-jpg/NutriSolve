"""KAN-117: meal type, diet type and cost on recipes (synthetic data only). No database is used."""

import sys
import unittest
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from recipes import RecipeIn, _planning_update_values

RECIPE = {"name": "Dal", "servings": 2, "ingredients": [{"name": "Lentils", "amount": 200, "unit": "g"}]}


class RecipePlanningTests(unittest.TestCase):

    def test_missing_values_are_unknown(self):
        recipe = RecipeIn(**RECIPE)
        self.assertEqual((recipe.meal_type, recipe.diet_type, recipe.cost_per_serving_pkr), (None, None, None))

    def test_allowed_values(self):
        for meal in ("breakfast", "lunch", "dinner", "snack"):
            self.assertEqual(RecipeIn(**RECIPE, meal_type=meal).meal_type, meal)
        for diet in ("vegetarian", "beef", "fish", "other_meat"):
            self.assertEqual(RecipeIn(**RECIPE, diet_type=diet).diet_type, diet)
        for cost in (1, 10000):
            self.assertEqual(RecipeIn(**RECIPE, cost_per_serving_pkr=cost).cost_per_serving_pkr, cost)

    def test_other_values_are_rejected(self):
        bad = ({"meal_type": "brunch"}, {"diet_type": "vegan"}, {"cost_per_serving_pkr": 0},
               {"cost_per_serving_pkr": 10001}, {"cost_per_serving_pkr": 12.5},
               {"cost_per_serving_pkr": float("nan")})
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                RecipeIn(**RECIPE, **change)

    def test_an_update_only_changes_the_fields_that_were_sent(self):
        # (sent, value) pairs for meal_type, diet_type and cost.
        self.assertEqual(_planning_update_values(RecipeIn(**RECIPE)),
                         (False, None, False, None, False, None))
        self.assertEqual(_planning_update_values(RecipeIn(**RECIPE, meal_type="lunch", cost_per_serving_pkr=None)),
                         (True, "lunch", False, None, True, None))


if __name__ == "__main__":
    unittest.main()
