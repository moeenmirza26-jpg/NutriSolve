---
name: nutrisolve-endpoint
description: Add or change a FastAPI endpoint in the NutriSolve backend following the project's rules for roles, validation, SQL, errors, schema changes and tests. Use for any work on routes in backend/, including new tables or columns an endpoint needs.
---

# NutriSolve endpoint

Read the closest existing module before writing: `backend/patients.py` for patient data,
`backend/recipes.py` for shared content, `backend/auth.py` for accounts and tokens.
All data is synthetic. Never put real patient data or real secrets in code or tests.

## Before coding

State these, and ask if any is unclear:

1. Method and path.
2. Which roles may call it (`patient`, `dietitian`, `admin`).
3. Whose rows the caller may touch.
4. Status codes for each failure.
5. Whether the schema changes.

## Routes and access

- Each module has `APIRouter(prefix=..., tags=[...], route_class=SafeRoute)`. A new router must
  also be included in `backend/main.py`.
- Guard with `user: dict = Depends(require_roles(...))`. Routes without sign-in are only for
  callers who have no password yet (register, login, invite).
- A patient route takes the patient id from `user['id']`, never from the request.
- A dietitian route taking `patient_id` must check the assignment (`_is_assigned_patient`, or
  a join on `dietitian_patient_assignments`). Unassigned returns 404, not 403.
- Admins do not get patient data unless the task says so.

## Request and response bodies

- Pydantic model with `model_config = ConfigDict(extra='forbid')`, plus a `response_model`.
- Client text uses `SafeStr` or `check_storable_text`, with a length limit.
- Numbers have bounds. Floats must reject NaN and Infinity (see `FiniteNumber` in `recipes.py`).
- Never accept `role`, `status`, `is_active` or a new row's id from the client.
- Unknown values stay `null`, never 0. `null` allergens means not checked; `[]` means none found.
- Money is whole PKR.

## SQL

- psycopg with `%s` or named parameters. f-strings only for constant column lists.
- `with connect() as conn:` then `conn.cursor(row_factory=dict_row)`. Writes that belong
  together go in one `with` block, so they are one transaction.
- Send email or call outside services after the transaction has committed.

## Errors

| Case | Status |
|---|---|
| Signed out or bad token | 401 |
| Wrong role | 403 |
| Missing row, or not this caller's patient | 404 |
| Duplicate (`UniqueViolation`), or saved from outdated data | 409 |
| Used or expired invite | 410 |
| Invalid input | 422 |

A form that edits a saved record sends `expected_updated_at`. Check it in the `WHERE` of the
`UPDATE` itself, not with a separate read first.

## Schema changes

- Put the change in a `*_schema.sql` file that is safe to run twice (`IF NOT EXISTS`) and
  drops nothing.
- Add an `init_*_db.py` script like `init_recipe_planning_db.py`.
- Keep `Literal` code lists in Python in step with the SQL `CHECK` constraints.
- Tell the user which script to run. Do not run it against their database yourself.

## Tests

Add `backend/tests/test_<feature>.py` with `unittest`, modelled on `tests/test_recipes.py`:
mock `connect` (and fail on any unmocked call), override `current_user` to set the role.

Cover: success, signed out (401), each refused role (403), another dietitian's patient (404),
invalid and unknown fields (422), and conflicts (409).

Run from `backend/`:

    python -m unittest discover -s tests

## Finish

Update the endpoint's section in `backend/README.md`, including the existing-database step if
there is one. Report which tests you ran and their results.
