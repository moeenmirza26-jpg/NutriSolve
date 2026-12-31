# KAN-95: recipe nutrition fields and standard units

Sprint backlog S2-08, product backlog PB-008. Written by Muddassar.

This describes what the code does at commit `4f80484`. Sources: `backend/recipes.py`,
`backend/recipes_schema.sql`, `backend/recipe_planning_schema.sql` and `frontend/src/lib/recipes.js`.

## Nutrition fields

All values are **per serving**. Each is optional, allows at most 2 decimal places, and can be 0.

| Field | Label | Unit | Allowed |
|---|---|---|---|
| `calories_kcal` | Calories | kcal | 0 to 5000 |
| `protein_g` | Protein | g | 0 to 500 |
| `carbs_g` | Carbohydrates | g | 0 to 500 |
| `fat_g` | Fat | g | 0 to 500 |
| `salt_g` | Salt | g | 0 to 50 |
| `free_sugars_g` | Free sugars | g | 0 to 500 |
| `saturated_fat_g` | Saturated fat | g | 0 to 500 |

An empty value is stored as `NULL` and shown as "Not known". It is never treated as 0.

## Recipe fields

| Field | Rule |
|---|---|
| `name` | Required, 1 to 120 characters, extra spaces removed, unique ignoring capitals |
| `servings` | Required, whole number from 1 to 50 |
| `status` | `draft` or `approved`. New and edited recipes become `draft` |
| `ingredients` | Required, 1 to 50 |

## Ingredient fields

| Field | Rule |
|---|---|
| `name` | Required, 1 to 80 characters |
| `amount` | Required, above 0 and up to 10000, at most 2 decimal places |
| `unit` | `g` (grams), `ml` (millilitres) or `piece` |
| `allergens` | `NULL` = not checked, empty list = checked and none found, or a list of codes |

Allergen codes: `peanuts`, `tree_nuts`, `milk`, `eggs`, `wheat`, `fish`, `shellfish`, `sesame`.

## Meal planner fields (KAN-117)

| Field | Unit | Allowed |
|---|---|---|
| `meal_type` | | `breakfast`, `lunch`, `dinner`, `snack` |
| `diet_type` | | `vegetarian`, `beef`, `fish`, `other_meat` (what the dish contains) |
| `cost_per_serving_pkr` | PKR, whole number | 1 to 10000 |

The recipe screen does not show or send these. Saving from the screen keeps their stored values.

## Open questions for the team

1. Should saturated fat be limited to total fat, and free sugars to carbohydrates? Neither is checked now.
2. What counts as "free sugars", and where do recipe nutrient values come from?
3. Is salt enough, or is sodium needed as well?
4. Who approves a recipe? The status exists, but the screen has no approve button.
5. Should an admin be able to fill in the meal planner fields on the screen?
