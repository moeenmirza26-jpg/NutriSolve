"""KAN-117: importing recipes from CSV (synthetic data only). No database is used."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from import_recipes import build_recipes, read_rows

HEADER = "recipe,servings,ingredient,amount,unit,allergens\n"


def load(text):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "recipes.csv")
        path.write_text(text, encoding="utf-8-sig")
        return build_recipes(read_rows(str(path)))


class RecipeImportTests(unittest.TestCase):

    def test_rows_with_one_name_become_one_recipe(self):
        recipes, rejected = load(HEADER + "Dal,2,Lentils,200,g,none\n dal ,,Ghee,10,G,milk\n")
        self.assertEqual(rejected, [])
        self.assertEqual([(i.name, i.unit, i.allergens) for i in recipes[0].ingredients],
                         [("Lentils", "g", []), ("Ghee", "g", ["milk"])])

    def test_blank_allergens_means_not_checked(self):
        recipes, _ = load(HEADER + "Dal,2,Lentils,200,g,\n")
        self.assertIsNone(recipes[0].ingredients[0].allergens)

    def test_one_bad_row_rejects_only_its_own_recipe(self):
        recipes, rejected = load(HEADER + "Dal,2,Lentils,200,g,\nDal,,Oil,1,spoon,\nRice,1,Rice,100,g,\n")
        self.assertEqual([r.name for r in recipes], ["Rice"])
        self.assertEqual(len(rejected), 1)
        self.assertIn("row 3, unit", rejected[0])

    def test_rows_that_disagree_are_rejected(self):
        recipes, rejected = load(HEADER + "Dal,2,Lentils,200,g,\nDal,3,Oil,5,ml,\n")
        self.assertEqual(recipes, [])
        self.assertIn("different values for servings", rejected[0])

    def test_problems_with_the_file_stop_the_import(self):
        for text in (HEADER.replace("allergens", "alergens") + "Dal,2,Lentils,200,g,\n",
                     HEADER + "Dal,2,Lentils,200,g,\n,,Yogurt,50,g,milk\n",
                     HEADER + "Dal,2,Lentils,200,g,milk,eggs\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                load(text)

    def test_the_example_file_is_valid(self):
        example = Path(__file__).resolve().parents[1] / "recipes_example.csv"
        recipes, rejected = build_recipes(read_rows(str(example)))
        self.assertEqual((len(recipes), rejected), (2, []))


if __name__ == "__main__":
    unittest.main()
