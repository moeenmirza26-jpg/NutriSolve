# Sprint 2 bug descriptions (KAN-108 to KAN-116)

Code and line numbers are from the application code as tested (same as `c943ceb`), not the latest `main`.
Commit `2c16a05` on `main` says it fixes these bugs. The fixes have not been retested.

## KAN-108: "None" is accepted while an allergen or condition is still stored

**Found in:** KAN-91, case V11, commit `a2a5683`

**Where the error occurs:** `PUT /patients/me` and `PUT /patients/assigned/{patient_id}`

**What we were doing:** Testing that a profile cannot say "None" and also hold an allergen or condition. We updated a profile that already had a stored allergen.

**Steps to reproduce:**

1. The stored profile has `allergens=['peanuts']`.
2. Send a valid update with `allergies: "None"` and leave out the `allergens` field.

**Expected:** 422 (to be confirmed by the team).

**Actual:** 200. The same happens with `medical_conditions` and `conditions`.

**Code:**

`backend/patients.py`, lines 29-35:

```python
def _check_answer(text: str, items: list | None, label: str) -> None:
    """A text answer is either "None" (no items), other text, or empty when items are given.
    The text "None" cannot be sent together with items."""
    if items:
        if text.lower() == 'none':
            raise ValueError(f'Choose items for {label}, or write "None" with no items; not both')
        return
```

`backend/patients.py`, lines 167-168:

```python
                 allergens=COALESCE(%s::text[], patient_profiles.allergens),
                 conditions=COALESCE(%s::text[], patient_profiles.conditions),
```

**Cause:** The check only looks at the lists sent in the request. `COALESCE` keeps the stored list when it is left out, so the profile would hold both "None" and `peanuts`. The web app never sends these lists, so a fix that returns 422 also needs the app to show and send them, or those users could not save "None".

**Test file:** `backend/tests/test_condition_allergy_validation.py`

**Limits:** The stored result was not checked on a real database.

## KAN-109: Deactivated patient's profile is still readable by the assigned dietitian

**Found in:** KAN-99, case A14, commit `e467611`

**Where the error occurs:** `GET /patients/assigned` and `GET /patients/assigned/{patient_id}`

**What we were doing:** Testing role-based access: what an assigned dietitian can read after a patient is deactivated.

**Steps to reproduce:**

1. A dietitian is assigned to a patient whose account has `is_active = false`.
2. Signed in as that dietitian, request the assigned list or that patient's profile.

**Expected:** The deactivated patient's profile is not returned (to be confirmed by the team).

**Actual:** Neither query checks that the patient is active.

**Code:**

`backend/patients.py`, lines 180-188:

```python
def list_assigned_patient_profiles(user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_ASSIGNED + """
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           WHERE a.dietitian_id=%s
                           ORDER BY p.updated_at DESC""", (user['id'],))
            return cur.fetchall()
```

`backend/patients.py`, lines 192-202:

```python
def get_assigned_patient_profile(patient_id: UUID, user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_ASSIGNED + """
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           WHERE a.dietitian_id=%s AND p.user_id=%s""",
                        (user['id'], patient_id))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
    return row
```

**Cause:** Both queries join the assignment but never require an active patient, unlike `_is_assigned_patient` and the roster.

**Test file:** `backend/tests/test_auth_access.py`

**Limits:** Found by checking the query with a mocked database and reading the code. Not reproduced on a real database. No backend route or script deactivates an account today.

## KAN-110: Food budget of NaN or Infinity returns 500 instead of 422

**Found in:** KAN-94, case P03, commit `04b21f8`

**Where the error occurs:** `PUT /patients/me/preferences`

**What we were doing:** Testing invalid values for the daily food budget.

**Steps to reproduce:**

1. Signed in as a patient, send otherwise valid preferences with `"daily_budget_pkr": NaN`.

**Expected:** 422.

**Actual:** 500, `ValueError: Out of range float values are not JSON compliant: nan`.

**Code:**

`backend/patients.py`, lines 434-440:

```python
class FoodPreferencesPayload(BaseModel):
    """PUT replaces the whole record, so all four fields are required. Null or an empty list is allowed."""
    model_config = ConfigDict(extra='forbid')
    diet_type: DietCode | None
    liked_foods: list[str] | None
    disliked_foods: list[str] | None
    daily_budget_pkr: int | None = Field(ge=200, le=10000)
```

**Cause:** Inferred: the value is rejected, but the 422 reply repeats it, and NaN cannot be written as JSON.

**Test file:** `backend/tests/test_preference_budget_validation.py`

**Limits:** Needs a client that sends non-standard JSON. The dietitian route was not run with these values.

## KAN-111: Food names with NUL or broken Unicode characters pass validation

**Found in:** KAN-94, case P09, commit `04b21f8`

**Where the error occurs:** `liked_foods` and `disliked_foods` on `PUT /patients/me/preferences`

**What we were doing:** Testing unusual characters in food names.

**Steps to reproduce:**

1. Signed in as a patient, save preferences with a food name containing `\u0000` or `\ud800`.

**Expected:** 422 (to be confirmed by the team).

**Actual:** The value reaches the database write. With a mocked database the reply is 200.

**Code:**

`backend/patients.py`, lines 414-431:

```python
def _clean_food_list(items: list[str] | None, label: str) -> list[str]:
    if items is None:
        return []
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in items:
        name = raw.strip()
        if not name:
            raise ValueError(f'{label} cannot contain blank items')
        if len(name) > FOOD_ITEM_MAX_LENGTH:
            raise ValueError(f'{label} items must be {FOOD_ITEM_MAX_LENGTH} characters or fewer')
        key = _food_key(name)
        if key not in seen:
            seen.add(key)
            cleaned.append(name)
    if len(cleaned) > FOOD_LIST_MAX_ITEMS:
        raise ValueError(f'{label} can have at most {FOOD_LIST_MAX_ITEMS} items')
    return cleaned
```

**Cause:** The function checks only for blank names, length and number of items.

**Test file:** `backend/tests/test_preference_budget_validation.py`

**Limits:** Not run on a real database, where a 500 is likely.

## KAN-112: Recipe NaN or Infinity returns 500 instead of 422

**Found in:** KAN-98, case R04, commit `9d2be49`

**Where the error occurs:** `POST /recipes`: `servings`, recipe name, ingredient name, `unit`, `allergens`, unknown fields, and a nutrient when `servings` is missing

**What we were doing:** Testing that NaN and Infinity are rejected everywhere in a new recipe.

**Steps to reproduce:**

1. Signed in as an admin, send an otherwise valid recipe with `"servings": NaN`.

**Expected:** 422. `backend/README.md` says NaN and Infinity are rejected for every number.

**Actual:** 500, `ValueError: Out of range float values are not JSON compliant: nan`.

**Code:**

`backend/recipes.py`, lines 38-47:

```python
def _finite_or_marker(value):
    """NaN and Infinity cannot be echoed back in a 422 response (the JSON encoder rejects them), so they
    are replaced by a text marker that fails as an ordinary invalid number."""
    if isinstance(value, float) and not math.isfinite(value):
        return 'not a finite number'
    return value


FiniteNumber = Annotated[float, BeforeValidator(_finite_or_marker)]
OptionalNumber = Annotated[float | None, BeforeValidator(_finite_or_marker)]
```

`backend/recipes.py`, lines 80-84:

```python
class RecipeIn(BaseModel):
    """Create and replace both use this body. The status is never set here: new recipes are draft."""
    model_config = ConfigDict(extra='forbid')
    name: str
    servings: int = Field(ge=1, le=50)
```

**Cause:** Inferred: only nutrient and amount values are replaced by `_finite_or_marker`. Other fields repeat the bad input in the 422 reply, which cannot be written as JSON.

**Test file:** `backend/tests/test_recipe_acceptance.py`

**Limits:** Needs a client that sends non-standard JSON. `PUT` was not run with these values.

## KAN-113: Recipe names accept NUL or broken Unicode characters

**Found in:** KAN-98, cases R05 and D10, commit `9d2be49`

**Where the error occurs:** Recipe and ingredient names on create and replace

**What we were doing:** Testing unusual characters in recipe names, with a mocked database and a temporary real one.

**Steps to reproduce:**

1. Signed in as an admin, create a recipe whose name contains `\u0000` or `\ud800`.

**Expected:** 422 (to be confirmed by the team).

**Actual:** A NUL gives 500 on a real database. A lone surrogate passes validation; with a mocked database an ingredient name gives 500 and a recipe name reaches the database write.

**Code:**

`backend/recipes.py`, lines 28-35:

```python
def _collapse_name(value: str, label: str, max_length: int) -> str:
    """Trims and collapses inner spaces, so 'Chana   Chaat ' is saved as 'Chana Chaat'."""
    cleaned = ' '.join(value.split())
    if not cleaned:
        raise ValueError(f'{label} cannot be blank')
    if len(cleaned) > max_length:
        raise ValueError(f'{label} must be {max_length} characters or fewer')
    return cleaned
```

**Cause:** The function checks only for blank names and length.

**Test file:** `backend/tests/test_recipe_acceptance.py`

**Limits:** A lone surrogate was not run on a real database. The D10 case is in `test_recipe_database.py`.

## KAN-114: Very large recipe list offset returns 500

**Found in:** KAN-98, case D09, commit `9d2be49`

**Where the error occurs:** `GET /recipes`

**What we were doing:** Testing recipe list paging on a temporary real database.

**Steps to reproduce:**

1. Signed in as an admin or dietitian, request `/recipes?offset=99999999999999999999`.

**Expected:** 422 or an empty list (to be confirmed by the team).

**Actual:** 500. The database log shows `ERROR: bigint out of range`.

**Code:**

`backend/recipes.py`, lines 209-213:

```python
def list_recipes(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                 user: dict = Depends(require_roles('admin', 'dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(f'SELECT {RECIPE_COLUMNS} FROM recipes ORDER BY name, id LIMIT %s OFFSET %s', (limit, offset))
```

**Cause:** `offset` has a lower limit of 0 and no upper limit.

**Test file:** `backend/tests/test_recipe_database.py`

**Limits:** The test is skipped unless a temporary test database is set up.

## KAN-115: Invite returns 500 if marking it as sent fails

**Found in:** KAN-107, case I07, commit `9c1da85`

**Where the error occurs:** `deliver_invite`, used by `POST /patients/accounts` and invite resend

**What we were doing:** Testing what happens if the database fails just after the invite email is sent.

**Steps to reproduce:**

1. Signed in as a dietitian, create a patient account.
2. Simulate a database failure at the `UPDATE patient_invites SET sent = TRUE` step.

**Expected:** The account is reported as created (201), or the resend as done (200).

**Actual:** 500, although the account was saved and the email sent. On the temporary database the roster then showed `failed`, the link worked, and creating the account again gave 409.

**Code:**

`backend/invites.py`, lines 50-67:

```python
def deliver_invite(patient_id: UUID, token: str, to: str, patient_name: str, dietitian_name: str) -> bool:
    """Send the invite email, then mark the invite as sent. Call only after the account transaction has committed.

    Returns False on any failure, including a missing setting. Logs the error type only.
    """
    try:
        link = f"{mailer.app_base_url().rstrip('/')}/invite#token={token}"
        mailer.send_invite_email(to, patient_name, dietitian_name, link)
    except Exception as exc:  # any failure means "not sent"; the account itself is kept
        logger.error("Invite email failed (%s)", type(exc).__name__)
        return False
    # The hash match means an older send cannot mark a newer invite as sent.
    with connect() as conn:
        conn.execute(
            "UPDATE patient_invites SET sent = TRUE, updated_at = NOW() WHERE patient_id = %s AND token_hash = %s",
            (patient_id, hash_token(token)),
        )
    return True
```

**Cause:** The `UPDATE` is outside the `try`, so its error reaches the caller.

**Test file:** `backend/tests/test_invite_acceptance.py`

**Limits:** The failure was simulated. Resend was not run for this case.

## KAN-116: Invite routes return 500 for unstorable characters

**Found in:** KAN-107, cases I12 and D10, commit `9c1da85`

**Where the error occurs:** `POST /auth/invite/check`, `POST /auth/invite/accept` and `POST /patients/accounts`

**What we were doing:** Testing unusual characters in the invite token, new password and patient name.

**Steps to reproduce:**

1. Send a lone surrogate (`\ud800`) in `token` (no sign-in needed) or in `new_password`.
2. Or, as a dietitian, create an account with a lone surrogate or `\u0000` in `full_name`.

**Expected:** 422, or 404 for a token (to be confirmed by the team).

**Actual:** 500: `UnicodeEncodeError` for a lone surrogate, `DataError` for a NUL in the name (nothing saved).

**Code:**

`backend/invites.py`, lines 28-29:

```python
def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
```

`backend/auth.py`, lines 262-273:

```python
class InviteTokenPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=1, max_length=200)


class InviteAcceptPayload(InviteTokenPayload):
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def new_password_rules(cls, value):
        return check_password_rules(value)
```

`backend/patients.py`, lines 296-304:

```python
class CreatePatientAccountPayload(ProfilePayload, EmailPayload):
    full_name: str = Field(min_length=2, max_length=100)

    @field_validator('full_name')
    @classmethod
    def name_has_two_characters_after_trimming(cls, value: str):
        if len(value.strip()) < 2:
            raise ValueError('Full name must contain at least two non-space characters')
        return value
```

**Cause:** Inferred from the errors: the models limit length only, so the characters reach text encoding or the database.

**Test file:** `backend/tests/test_invite_acceptance.py`

**Limits:** The D10 case is in `test_invite_database.py` and needs a temporary test database.
