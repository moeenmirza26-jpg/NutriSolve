"""KAN-101: regression tests for the adult nutrition estimate.

Expected values are worked out by hand from the published rules, not copied from the program's output:
Mifflin-St Jeor resting energy, the usual activity factors, adult AMDR ranges, and 14 g fibre per 1000 kcal.
No database is used.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pydantic import ValidationError
from nutrition import NutritionInput, calculate

MALE = dict(age=30, weight_kg=70, height_cm=175, equation_sex='male', activity_level='sedentary')
FEMALE = dict(age=40, weight_kg=60, height_cm=165, equation_sex='female', activity_level='moderate')


def estimate(base=MALE, **changes):
    return calculate(NutritionInput(**{**base, **changes}))


class FormulaTests(unittest.TestCase):
    def test_worked_example_every_figure(self):
        # 10*60 + 6.25*165 - 5*40 - 161 = 1270.25; x 1.55 = 1968.89
        out = estimate(FEMALE)
        self.assertEqual(out.resting_energy_kcal, 1270)
        self.assertEqual(out.maintenance_energy_kcal, 1969)
        self.assertEqual((out.carbohydrates.minimum_g, out.carbohydrates.maximum_g), (221.5, 320.0))
        self.assertEqual((out.protein.minimum_g, out.protein.maximum_g), (49.2, 172.3))
        self.assertEqual((out.fat.minimum_g, out.fat.maximum_g), (43.8, 76.6))
        self.assertEqual(out.fiber_reference_g, 27.6)
        self.assertEqual(out.carbohydrate_rda_g, 130)
        self.assertEqual(out.protein_rda_g, 46)

    def test_activity_factors(self):
        # Resting energy 1648.75 for each.
        expected = {'sedentary': (1.2, 1979), 'light': (1.375, 2267), 'moderate': (1.55, 2556),
                    'active': (1.725, 2844), 'very_active': (1.9, 3133)}
        for level, (factor, energy) in expected.items():
            with self.subTest(level=level):
                out = estimate(activity_level=level)
                self.assertEqual(out.activity_multiplier, factor)
                self.assertEqual(out.maintenance_energy_kcal, energy)

    def test_sex_changes_resting_energy_by_166(self):
        male = estimate(weight_kg=70.1)
        female = estimate(weight_kg=70.1, equation_sex='female')
        self.assertEqual(male.resting_energy_kcal - female.resting_energy_kcal, 166)


class BoundaryTests(unittest.TestCase):
    def test_age_groups_at_each_edge(self):
        for age, group in [(19, '19–30'), (30, '19–30'), (31, '31–50'), (50, '31–50'),
                           (51, '51–78 (reference group 51+)'), (78, '51–78 (reference group 51+)')]:
            with self.subTest(age=age):
                self.assertEqual(estimate(age=age).age_group, group)

    def test_limits_are_accepted(self):
        for changes in [{'age': 19}, {'age': 78}, {'weight_kg': 20}, {'weight_kg': 300},
                        {'height_cm': 100}, {'height_cm': 230}]:
            with self.subTest(**changes):
                estimate(**changes)

    def test_just_outside_limits_is_refused(self):
        for changes in [{'age': 18}, {'age': 79}, {'weight_kg': 19.9}, {'weight_kg': 300.1},
                        {'height_cm': 99.9}, {'height_cm': 230.1}]:
            with self.subTest(**changes), self.assertRaises(ValidationError):
                estimate(**changes)

    def test_smallest_and_largest_people_give_sensible_figures(self):
        small = estimate(age=78, weight_kg=20, height_cm=100, equation_sex='female')
        large = estimate(age=19, weight_kg=300, height_cm=230, activity_level='very_active')
        for out in (small, large):
            self.assertGreater(out.resting_energy_kcal, 0)
            for macro in (out.carbohydrates, out.protein, out.fat):
                self.assertLess(0, macro.minimum_g)
                self.assertLess(macro.minimum_g, macro.maximum_g)


class BadInputTests(unittest.TestCase):
    def test_zero_negative_and_non_finite_are_refused(self):
        for field in ('age', 'weight_kg', 'height_cm'):
            for value in (0, -1, float('nan'), float('inf'), float('-inf')):
                with self.subTest(field=field, value=value), self.assertRaises(ValidationError):
                    estimate(**{field: value})

    def test_each_field_is_required(self):
        for field in MALE:
            values = {key: value for key, value in MALE.items() if key != field}
            with self.subTest(field=field), self.assertRaises(ValidationError):
                NutritionInput(**values)

    def test_wrong_types_and_extra_fields_are_refused(self):
        for changes in [{'age': 30.5}, {'age': None}, {'weight_kg': 'heavy'}, {'equation_sex': 'other'},
                        {'activity_level': ''}, {'patient_id': '1'}]:
            with self.subTest(**changes), self.assertRaises(ValidationError):
                estimate(**changes)


if __name__ == '__main__':
    unittest.main()
