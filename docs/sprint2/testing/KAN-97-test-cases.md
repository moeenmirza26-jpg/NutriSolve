# KAN-97 test cases: recipe screens

Tester: Muddassar. Screens built by Affan.

Accounts (local database): the admin account, `dietitian@example.com` and `patient@example.com`.
Use a normal window for the admin and an InPrivate window for the dietitian. All recipes are made up.

Automated tests to run first, from `frontend`: `node --test tests/*.test.js`

## Manual cases

| ID | Checks | Steps | Expected result |
|---|---|---|---|
| R01 | Admin can add a recipe | Recipes, Add recipe: name `Test Daal`, servings `4`, calories `250`, protein `12`, salt `0`, free sugars empty. One ingredient: `Lentils`, `200`, grams, "Checked, none found". Save. | Saved as Draft; Salt shows 0 g, Free sugars shows Not known, allergens show None found. |
| R02 | Unchecked allergens are flagged | Edit, add ingredient `Yogurt`, `100`, millilitres, "Not checked". Save. | The recipe says it is not fully checked. |
| R03 | Allergens are shown | Edit Yogurt: "Contains allergens", tick Milk. Save. | Milk is shown for the recipe and no longer "not fully checked". |
| R04 | "Contains" needs a ticked allergen | Edit Yogurt, untick Milk, keep "Contains allergens", Save. | Refused: "Tick at least one allergen, or choose another answer." |
| R05 | Required fields | Add recipe and press Save with everything empty. | Errors for recipe name, servings, ingredient name and amount; nothing saved. |
| R06 | Wrong numbers are refused | On a recipe form try servings `0` and `51`, calories `5001` and `1,000`, ingredient amount `0`. | Each is refused with a message; nothing saved. |
| R07 | Duplicate name is refused | Add another recipe named `Test Daal` with valid values. | "A recipe with that name already exists." |
| R08 | Cancel does not save | Edit Test Daal, change calories, Cancel, Discard changes. | A discard question appears; calories are unchanged. |
| R09 | Dietitian can only read | Dietitian opens Recipes and then Test Daal. | The recipe is visible; there is no Add recipe or Edit recipe button. |
| R10 | Patient has no recipes | Sign in as the patient and look at the menu. | No recipe list is available. |

## Not covered

Paging past 20 recipes, the limit of 50 ingredients, approved recipes (the screen has no approve button),
removing recipes (no delete button), mobile layout and screen readers.
