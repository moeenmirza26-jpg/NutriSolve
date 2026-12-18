import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pydantic import ValidationError
from nutrition import NutritionInput, calculate

class NutritionTests(unittest.TestCase):
    def test_male_reference(self):
        out = calculate(NutritionInput(age=30, weight_kg=70, height_cm=175, equation_sex='male', activity_level='sedentary'))
        self.assertEqual(out.resting_energy_kcal, 1649)
        self.assertEqual(out.maintenance_energy_kcal, 1979)
        self.assertEqual(out.age_group, '19–30')
        self.assertEqual(out.carbohydrate_rda_g, 130)
        self.assertEqual(out.protein_rda_g, 56)
    def test_female_reference(self):
        out = calculate(NutritionInput(age=40, weight_kg=60, height_cm=165, equation_sex='female', activity_level='moderate'))
        self.assertEqual(out.resting_energy_kcal, 1270)
        self.assertEqual(out.age_group, '31–50')
        self.assertEqual(out.protein_rda_g, 46)
    def test_age_group(self):
        out = calculate(NutritionInput(age=65, weight_kg=70, height_cm=175, equation_sex='male', activity_level='light'))
        self.assertIn('51+', out.age_group)
    def test_reject_minor_and_non_finite(self):
        with self.assertRaises(ValidationError):
            NutritionInput(age=0, weight_kg=70, height_cm=175, equation_sex='male', activity_level='moderate')
        with self.assertRaises(ValidationError):
            NutritionInput(age=30, weight_kg=float('nan'), height_cm=175, equation_sex='male', activity_level='moderate')
    def test_invalid_activity(self):
        with self.assertRaises(ValidationError):
            NutritionInput(age=30, weight_kg=70, height_cm=175, equation_sex='male', activity_level='extreme')

if __name__ == '__main__':
    unittest.main()
