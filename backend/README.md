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
