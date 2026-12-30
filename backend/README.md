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
- On an update, "None" returns 422 if the list is left out and the stored list still has codes. Send `[]` to clear it.
- `PUT /patients/me` and `PUT /patients/assigned/{patient_id}` must send `expected_updated_at`: the `updated_at` from the `GET` the form was opened with, unchanged, or `null` when no profile was saved yet. If someone saved after the form was opened, the save returns 409 and changes nothing.
- `equation_sex` is optional: `male`, `female` or `null`. It is the sex used by the energy equation. Leaving it out, or sending `null`, keeps the stored value. Existing databases need `init_patient_sex_db.py` run once.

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
| `expected_updated_at` | date and time or `null` | `PUT` only. The `updated_at` from the `GET` the form was opened with, sent back unchanged. `null` when nothing was saved yet |

**Rules**

- `PUT` replaces the whole record. All five fields must be sent, although `null` and `[]` are allowed. A missing field returns 422, so a partial form cannot wipe saved data.
- A save made from outdated data returns 409 and changes nothing. This happens when the record was saved after the form was opened, for example by the dietitian while the patient was editing. Load the record again before saving.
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

**Planning fields (for the meal planner)**, all optional:

| Field | Rule |
|---|---|
| `meal_type` | `breakfast`, `lunch`, `dinner` or `snack` |
| `diet_type` | what the dish contains: `vegetarian`, `beef`, `fish` or `other_meat` |
| `cost_per_serving_pkr` | whole number, 1 to 10000 |

On `PUT`, a planning field that is left out keeps its stored value, and `null` clears it. Existing databases need `init_recipe_planning_db.py` run once.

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

**Importing recipes (CSV).** `import_recipes.py` adds many recipes at once. Copy the layout of `recipes_example.csv`, with **one row per ingredient**, and save from Excel as "CSV UTF-8".

| Column | What to put |
|---|---|
| `recipe` | the recipe name, on every row |
| `servings`, `meal_type`, `diet_type`, `cost_per_serving_pkr`, nutrient columns | on the recipe's first row. Nutrients and cost are **per serving** |
| `ingredient`, `amount`, `unit` | one ingredient per row. Amounts are for the **whole recipe** |
| `allergens` | codes separated by `;`, `none` if checked with none found, blank if not checked |

Required columns: `recipe`, `servings`, `ingredient`, `amount`, `unit`, `allergens`. Run from the project root:

    .\backend\.venv\Scripts\python.exe .\backend\import_recipes.py my_recipes.csv --check
    .\backend\.venv\Scripts\python.exe .\backend\import_recipes.py my_recipes.csv

`--check` only reports. A recipe with any mistake is rejected whole and listed with the row number. A name already in the database is skipped, so running a file twice is safe. Imported recipes are drafts.

**First admin account:** run `create_admin.py` from the project root in the terminal. It asks for a name, email and password, and you type the password at the prompt.

## Patient sign-in invites (for the app and the email step)

A dietitian creates a patient account and the patient sets their own password through an emailed link. No password is ever returned by the API.

**Endpoints**

| Who | Method and path | What it does |
|---|---|---|
| Dietitian | `POST /patients/accounts` | Creates the account, profile and assignment, then emails the invite. Returns `invite_status`, never a password or link. |
| Dietitian (assigned patient only) | `POST /patients/assigned/{patient_id}/invite` | Sends a fresh invite, optionally to a corrected `email`. The earlier link stops working. |
| Dietitian | `GET /patients/roster` | Each patient now also has `email` and `invite_status`. |
| Anyone (no sign-in) | `POST /auth/invite/check` | Body `{"token": "..."}`. Returns `patient_first_name` and `dietitian_name`. Changes nothing. |
| Anyone (no sign-in) | `POST /auth/invite/accept` | Body `{"token": "...", "new_password": "..."}`. Returns 204. The patient then signs in normally. |

**The link**

`APP_BASE_URL` + `/invite#token=` + the token. The token is random, works once and lasts 48 hours. Only its SHA-256 hash is stored. Tokens and links are never logged or returned.

**Invite status** (checked in this order)

| Status | Meaning |
|---|---|
| `null` | No invite exists |
| `accepted` | The patient has set a password |
| `failed` | The email could not be sent. The account is kept, and the dietitian can resend. |
| `expired` | The 48 hours have passed. Resend to get a new link. |
| `pending` | Sent, not yet used, still valid |

**Errors for check and accept**

| Case | Status | Message |
|---|---|---|
| Unknown, replaced or inactive account | 404 | This link is not valid. |
| Already used | 410 | This link was already used. |
| Expired | 410 | This link has expired. |

A token longer than 200 characters returns 422. None of these errors changes anything.

**Rules**

- The new password follows the usual rules: 8 to 128 characters, one uppercase letter and one special character. A weak password returns 422 and the invite stays unused.
- Accepting an invite locks its row first, so two requests with one link cannot both succeed.
- The resend endpoint never changes a password the patient has chosen. If the patient already accepted, it returns 409.
- A dietitian can only send invites to their own assigned patients. Others get 404. Patients and admins get 403.
- The account is created before the email is sent. If the email fails, the account stays and the response says `failed`.

**Settings** (in the environment or `backend/.env`; placeholders are in `.env.example`)

| Setting | Meaning |
|---|---|
| `SMTP_HOST` | Mail server host name |
| `SMTP_PORT` | Port, usually 587 (STARTTLS) |
| `SMTP_USERNAME` | Login and the sender address |
| `SMTP_PASSWORD` | Login password. Never printed or logged. |
| `APP_BASE_URL` | Address of the web app, used to build invite links |

A missing setting makes the email fail with a message that names the setting only. Check the settings with `python send_test_email.py` in the terminal.
