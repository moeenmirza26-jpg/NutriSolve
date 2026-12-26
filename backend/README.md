NutriSolve FastAPI backend application.

## Allergies and medical conditions (for the form)

Patient profiles have two kinds of answer. Send both.

**Coded lists** (`allergens` and `conditions`). Each is a list of codes; send only these codes:

| Field | Code | Label |
|---|---|---|
| `allergens` | `peanuts` | Peanuts |
| `allergens` | `tree_nuts` | Tree nuts |
| `allergens` | `milk` | Milk |
| `allergens` | `eggs` | Eggs |
| `allergens` | `wheat` | Wheat |
| `allergens` | `fish` | Fish |
| `allergens` | `shellfish` | Shellfish |
| `allergens` | `sesame` | Sesame |
| `conditions` | `high_blood_pressure` | High blood pressure |
| `conditions` | `type_2_diabetes` | Type 2 diabetes |
| `conditions` | `high_cholesterol` | High cholesterol |

**Free text** (`allergies` and `medical_conditions`) is for anything not in the lists ("Other").

**Rules**

- Both lists are optional in a request. Leave one out on an update and the stored list is kept. Leave one out on a create and it is stored empty. Send `[]` to clear a list.
- Duplicates are removed. An unknown code returns 422.
- A free-text field may be empty only when its list has at least one code.
- Free text "None" (any capitals) cannot be sent with a non-empty list. Use one or the other.
- With no list and no codes, the free text still has to be answered: enter "None" if there are none.

## Food preferences and daily budget (for the form)

Each patient can have one preferences record. Amounts are in PKR.

**Endpoints**

| Who | Method and path |
|---|---|
| Patient, own record | `GET /patients/me/preferences`, `PUT /patients/me/preferences` |
| Assigned dietitian | `GET /patients/assigned/{patient_id}/preferences`, `PUT /patients/assigned/{patient_id}/preferences` |

An unassigned patient gives the dietitian a 404. Admins are refused (403). A signed-out request is refused (401).

**Fields**

| Field | Type | Notes |
|---|---|---|
| `diet_type` | code or `null` | `no_restriction` (No restriction), `vegetarian` (Vegetarian), `no_beef` (No beef), `no_fish` (No fish) |
| `liked_foods` | list of text | Up to 30 items |
| `disliked_foods` | list of text | Up to 30 items |
| `daily_budget_pkr` | whole number or `null` | From 200 to 10000 |

**Rules**

- `PUT` replaces the whole record. All four fields must be sent, although `null` and `[]` are allowed. A missing field returns 422, so a partial form cannot wipe saved data.
- A `GET` with nothing saved returns 200 with empty values (`null` and `[]`), not 404.
- Each food item is trimmed. It must be 1 to 50 characters, and blank items return 422.
- Duplicates are removed, ignoring capitals and extra spaces. The first spelling is kept.
- The same food cannot be in both lists. The check ignores capitals and extra spaces, so "Rice" and " rice " clash. This returns 422.
- Unknown fields return 422.
- Every save sets `updated_at` and `updated_by`, which is the patient or dietitian who saved.

## Recipes (for Affan and Muddassar)

Recipes hold nutrition per serving and an ingredient list. Admins create and edit them. Admins and dietitians read them. Patients cannot use these endpoints.

**Endpoints**

| Who | Method and path |
|---|---|
| Admin | `POST /recipes` (201), `PUT /recipes/{id}` (replaces the recipe and its whole ingredient list) |
| Admin and dietitian | `GET /recipes?limit=50&offset=0` (limit 1 to 100), `GET /recipes/{id}` |

Errors: 401 when signed out, 403 for the wrong role, 404 for a missing recipe, 409 for a duplicate name, 422 for invalid data.

**Recipe fields**

| Field | Rule |
|---|---|
| `name` | 1 to 120 characters after trimming; spaces collapsed; unique ignoring capitals |
| `servings` | whole number, 1 to 50 |
| `calories_kcal` | per serving, 0 to 5000 |
| `protein_g`, `carbs_g`, `fat_g`, `free_sugars_g`, `saturated_fat_g` | per serving, 0 to 500 grams each |
| `salt_g` | per serving, 0 to 50 grams |
| `ingredients` | list of 1 to 50 ingredients |

Leave a nutrient out, or send `null`, when it is unknown. It is stored and returned as `null`, never as 0. The status is set by the server: a new recipe is `draft`, and any edit sets it back to `draft`. Approval is not in this release.

**Ingredient fields**

| Field | Rule |
|---|---|
| `name` | 1 to 80 characters after trimming; spaces collapsed |
| `amount` | above 0, up to 10000, at most 2 decimal places |
| `unit` | `g` (grams), `ml` (millilitres) or `piece` |
| `allergens` | a list of codes, or `null` when not checked. `[]` means checked and none found |

Allergen codes: `peanuts`, `tree_nuts`, `milk`, `eggs`, `wheat`, `fish`, `shellfish`, `sesame`.

**Rules**

- Ingredients are numbered from 0 in the order sent. Clients don't send positions.
- `PUT` replaces the recipe and its ingredients in one transaction.
- NaN and Infinity are rejected for every number.
- Unknown fields, including `status`, return 422.
- Duplicate allergen codes in one ingredient are removed.

**First admin account:** run `create_admin.py` from the project root in the terminal. It asks for a name, email and password, and you type the password at the prompt.
