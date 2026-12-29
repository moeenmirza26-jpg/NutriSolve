"""NutriSolve Sprint 1 patient profile API (synthetic data only).

Patient self-service profile CRUD and assigned-dietitian read access.
No patient directory or appointment mechanism is exposed to untrusted users.
A production health-data system needs clinical privacy/security review.
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from auth import EmailPayload, current_user, hash_password, require_roles
from database import connect
from invites import InviteStatus, deliver_invite, invite_expiry, invite_status, new_invite_token
from validation import SafeRoute, SafeStr, check_storable_text

router = APIRouter(prefix='/patients', tags=['Patient Profiles'], route_class=SafeRoute)

# KAN-88/89: coded allergen and condition lists. Keep these in step with patient_conditions_schema.sql.
AllergenCode = Literal['peanuts', 'tree_nuts', 'milk', 'eggs', 'wheat', 'fish', 'shellfish', 'sesame']
ConditionCode = Literal['high_blood_pressure', 'type_2_diabetes', 'high_cholesterol']


def _check_answer(text: str, items: list | None, label: str) -> None:
    """A text answer is either "None" (no items), other text, or empty when items are given.
    The text "None" cannot be sent together with items."""
    if items:
        if text.lower() == 'none':
            raise ValueError(f'Choose items for {label}, or write "None" with no items; not both')
        return
    if not text:
        raise ValueError('Enter "None" if there are none')


class ProfilePayload(BaseModel):
    model_config = ConfigDict(extra='forbid')
    # KAN-44: all fields are required on write. Allergies and medical conditions
    # must be answered explicitly (enter "None" if there are none).
    date_of_birth: date
    height_cm: Decimal = Field(ge=50, le=250, max_digits=5, decimal_places=1)
    weight_kg: Decimal = Field(ge=10, le=400, max_digits=5, decimal_places=1)
    activity_level: str
    dietary_goal: str
    # "Other" allergies and conditions in free text. Empty only when the matching list has items.
    allergies: SafeStr = Field(max_length=2000)
    medical_conditions: SafeStr = Field(max_length=2000)
    # KAN-89: coded lists. Omitted on update keeps the stored list; omitted on create stores an empty list.
    allergens: list[AllergenCode] | None = None
    conditions: list[ConditionCode] | None = None
    # The sex used by the energy equation. Omitted or null on update keeps the stored value.
    equation_sex: Literal['male', 'female'] | None = None

    @field_validator('date_of_birth')
    @classmethod
    def validate_birth_date(cls, value: date):
        if value > date.today() or value.year < 1900:
            raise ValueError('Enter a valid date of birth')
        return value

    @field_validator('activity_level')
    @classmethod
    def validate_activity(cls, value):
        choices = {'sedentary', 'light', 'moderate', 'active', 'very_active'}
        if value not in choices:
            raise ValueError(f'Activity level must be one of: {", ".join(sorted(choices))}')
        return value

    @field_validator('dietary_goal')
    @classmethod
    def validate_goal(cls, value):
        choices = {'maintenance', 'weight_loss', 'weight_gain', 'general_health'}
        if value not in choices:
            raise ValueError(f'Dietary goal must be one of: {", ".join(sorted(choices))}')
        return value

    @field_validator('allergens', 'conditions')
    @classmethod
    def remove_duplicates(cls, value):
        return None if value is None else list(dict.fromkeys(value))

    @model_validator(mode='after')
    def check_answers(self):
        self.allergies = self.allergies.strip()
        self.medical_conditions = self.medical_conditions.strip()
        _check_answer(self.allergies, self.allergens, 'allergies')
        _check_answer(self.medical_conditions, self.conditions, 'medical conditions')
        return self


class ProfileUpdatePayload(ProfilePayload):
    """expected_updated_at is the updated_at the form was opened with, or null when no profile was saved yet."""
    expected_updated_at: AwareDatetime | None


# Read model: optional fields so that profiles saved before KAN-44 still load.
class ProfileOut(BaseModel):
    user_id: UUID
    date_of_birth: date | None = None
    height_cm: Decimal | None = None
    weight_kg: Decimal | None = None
    activity_level: str | None = None
    dietary_goal: str | None = None
    allergies: str = ''
    medical_conditions: str = ''
    allergens: list[str] = []
    conditions: list[str] = []
    equation_sex: str | None = None
    updated_at: datetime | None = None


class AssignedPatientOut(ProfileOut):
    full_name: str
    patient_number: int


_FIELDS = ('date_of_birth', 'height_cm', 'weight_kg', 'activity_level',
           'dietary_goal', 'allergies', 'medical_conditions')

_SELECT_PROFILE = """SELECT user_id, date_of_birth, height_cm, weight_kg,
                            activity_level, dietary_goal, allergies, medical_conditions,
                            allergens, conditions, equation_sex, updated_at
                     FROM patient_profiles WHERE user_id=%s"""

_RETURNING = """RETURNING user_id, date_of_birth, height_cm, weight_kg,
                          activity_level, dietary_goal, allergies, medical_conditions,
                          allergens, conditions, equation_sex, updated_at"""

_SELECT_ASSIGNED = """SELECT p.user_id, u.full_name, u.patient_number, p.date_of_birth, p.height_cm, p.weight_kg,
                              p.activity_level, p.dietary_goal, p.allergies, p.medical_conditions,
                              p.allergens, p.conditions, p.equation_sex, p.updated_at
                       FROM patient_profiles p
                       JOIN auth_users u ON u.id=p.user_id"""


def _params(values: dict) -> tuple:
    """The scalar and text fields, in the order of _FIELDS."""
    return tuple(values[field] for field in _FIELDS)


def _load_profile(user_id: UUID):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_PROFILE, (user_id,))
            return cur.fetchone()


def _profile_changed() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, 'This profile has changed since you opened it')


def _reject_none_over_stored_list(cur, patient_id: UUID, values: dict) -> None:
    """A list left out of an update is kept, so "None" must be checked against the stored list too."""
    checks = [(text, items, label) for text, items, label in (
        ('allergies', 'allergens', 'allergies'),
        ('medical_conditions', 'conditions', 'medical conditions'))
        if values[items] is None and values[text].lower() == 'none']
    if not checks:
        return
    # Locked until the update in the same transaction commits.
    cur.execute('SELECT allergens, conditions FROM patient_profiles WHERE user_id=%s FOR UPDATE', (patient_id,))
    stored = cur.fetchone()
    for _, items, label in checks:
        if stored and stored[items]:
            raise HTTPException(422, f'{label.capitalize()} are still listed. Send an empty {items} list to clear them')


@router.get('/me', response_model=ProfileOut)
def get_my_profile(user: dict = Depends(require_roles('patient'))):
    row = _load_profile(user['id'])
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not created')
    return row


@router.put('/me', response_model=ProfileOut)
def upsert_my_profile(payload: ProfileUpdatePayload, user: dict = Depends(require_roles('patient'))):
    values = payload.model_dump()
    # A list left out keeps the stored list on update. On insert, it becomes an empty list.
    # The last WHERE allows the update only if nobody has saved since the form was opened.
    sql = """INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions, equation_sex, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))
                ON CONFLICT (user_id) DO UPDATE SET
                 date_of_birth=EXCLUDED.date_of_birth,
                 height_cm=EXCLUDED.height_cm,
                 weight_kg=EXCLUDED.weight_kg,
                 activity_level=EXCLUDED.activity_level,
                 dietary_goal=EXCLUDED.dietary_goal,
                 allergies=EXCLUDED.allergies,
                 medical_conditions=EXCLUDED.medical_conditions,
                 equation_sex=COALESCE(EXCLUDED.equation_sex, patient_profiles.equation_sex),
                 allergens=COALESCE(%s::text[], patient_profiles.allergens),
                 conditions=COALESCE(%s::text[], patient_profiles.conditions),
                 updated_at=NOW()
                WHERE patient_profiles.updated_at=%s
             """ + _RETURNING
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            _reject_none_over_stored_list(cur, user['id'], values)
            cur.execute(sql, (user['id'], *_params(values), values['equation_sex'],
                              values['allergens'], values['conditions'],
                              values['allergens'], values['conditions'],
                              values['expected_updated_at']))
            row = cur.fetchone()
    if row is None:
        raise _profile_changed()
    return row


@router.get('/assigned', response_model=list[AssignedPatientOut])
def list_assigned_patient_profiles(user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_ASSIGNED + """
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           WHERE a.dietitian_id=%s AND u.role='patient' AND u.is_active
                           ORDER BY p.updated_at DESC""", (user['id'],))
            return cur.fetchall()


@router.get('/assigned/{patient_id}', response_model=AssignedPatientOut)
def get_assigned_patient_profile(patient_id: UUID, user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_ASSIGNED + """
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           WHERE a.dietitian_id=%s AND p.user_id=%s AND u.role='patient' AND u.is_active""",
                        (user['id'], patient_id))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
    return row


def _is_assigned_patient(cur, dietitian_id: UUID, patient_id: UUID) -> bool:
    cur.execute("""SELECT 1 FROM dietitian_patient_assignments a
                   JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                   JOIN auth_users p ON p.id=a.patient_id AND p.role='patient' AND p.is_active
                   WHERE a.dietitian_id=%s AND a.patient_id=%s""", (dietitian_id, patient_id))
    return cur.fetchone() is not None


@router.post('/assigned/{patient_id}', response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
def create_assigned_patient_profile(patient_id: UUID, payload: ProfilePayload,
                                    user: dict = Depends(require_roles('dietitian'))):
    values = payload.model_dump()
    sql = """INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions, equation_sex, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))
                ON CONFLICT (user_id) DO NOTHING
             """ + _RETURNING
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            cur.execute(sql, (patient_id, *_params(values), values['equation_sex'],
                              values['allergens'], values['conditions']))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'Patient profile already exists; use PUT to update it')
    return row


@router.put('/assigned/{patient_id}', response_model=ProfileOut)
def update_assigned_patient_profile(patient_id: UUID, payload: ProfileUpdatePayload,
                                    user: dict = Depends(require_roles('dietitian'))):
    values = payload.model_dump()
    assignments = ', '.join(f'{field}=%s' for field in _FIELDS)
    sql = (f"""UPDATE patient_profiles SET {assignments},
                              equation_sex=COALESCE(%s, equation_sex),
                              allergens=COALESCE(%s::text[], allergens),
                              conditions=COALESCE(%s::text[], conditions),
                              updated_at=NOW()
                            WHERE user_id=%s AND updated_at=%s
                            """ + _RETURNING)
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            _reject_none_over_stored_list(cur, patient_id, values)
            cur.execute(sql, (*_params(values), values['equation_sex'], values['allergens'], values['conditions'],
                              patient_id, values['expected_updated_at']))
            row = cur.fetchone()
            if row is None:
                # Nothing was updated: either the profile changed, or there is no profile yet.
                cur.execute('SELECT 1 FROM patient_profiles WHERE user_id=%s', (patient_id,))
                if cur.fetchone() is not None:
                    raise _profile_changed()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
    return row


class RosterItem(BaseModel):
    patient_id: UUID
    full_name: str
    email: str
    patient_number: int
    has_profile: bool
    invite_status: InviteStatus | None = None


@router.get('/roster', response_model=list[RosterItem])
def list_assigned_roster(user: dict = Depends(require_roles('dietitian'))):
    # Every assigned patient, including those without a profile yet (names only for them).
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("""SELECT a.patient_id, u.full_name, u.email, u.patient_number,
                                  (p.user_id IS NOT NULL) AS has_profile,
                                  i.sent, i.accepted_at, i.expires_at
                           FROM dietitian_patient_assignments a
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           JOIN auth_users u ON u.id=a.patient_id AND u.role='patient' AND u.is_active
                           LEFT JOIN patient_profiles p ON p.user_id=a.patient_id
                           LEFT JOIN patient_invites i ON i.patient_id=a.patient_id
                           WHERE a.dietitian_id=%s
                           ORDER BY u.full_name""", (user['id'],))
            rows = cur.fetchall()
    now = datetime.now(timezone.utc)
    return [
        {
            'patient_id': row['patient_id'],
            'full_name': row['full_name'],
            'email': row['email'],
            'patient_number': row['patient_number'],
            'has_profile': row['has_profile'],
            'invite_status': invite_status(expires_at=row['expires_at'], sent=row['sent'],
                                           accepted_at=row['accepted_at'], now=now),
        }
        for row in rows
    ]


class CreatePatientAccountPayload(ProfilePayload, EmailPayload):
    full_name: SafeStr = Field(min_length=2, max_length=100)

    @field_validator('full_name')
    @classmethod
    def name_has_two_characters_after_trimming(cls, value: str):
        if len(value.strip()) < 2:
            raise ValueError('Full name must contain at least two non-space characters')
        return value


class CreatedPatientOut(BaseModel):
    patient_id: UUID
    patient_number: int
    full_name: str
    email: str
    # No password is returned. The patient sets their own password through the invite link.
    invite_status: InviteStatus | None


@router.post('/accounts', response_model=CreatedPatientOut, status_code=status.HTTP_201_CREATED)
def create_patient_account(payload: CreatePatientAccountPayload,
                           user: dict = Depends(require_roles('dietitian'))):
    # One transaction: account, profile, assignment to the calling dietitian only, and the invite.
    # The dietitian cannot choose another dietitian or an existing patient.
    patient_id = uuid4()
    full_name = payload.full_name.strip()
    email = str(payload.email).strip().lower()
    values = payload.model_dump()
    token, token_hash = new_invite_token()
    expires_at = invite_expiry()
    # A random password nobody knows. It is never returned, and the invite replaces it.
    unknown_password_hash = hash_password(secrets.token_urlsafe(32))
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            try:
                cur.execute("""INSERT INTO auth_users
                                   (id, full_name, email, password_hash, role, patient_number, must_change_password)
                               VALUES (%s,%s,%s,%s,'patient',nextval('patient_number_seq'),FALSE)
                               RETURNING patient_number""",
                            (patient_id, full_name, email, unknown_password_hash))
            except UniqueViolation:
                raise HTTPException(status.HTTP_409_CONFLICT, 'An account with that email already exists')
            patient_number = cur.fetchone()['patient_number']
            cur.execute("""INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions, equation_sex, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))""",
                (patient_id, *_params(values), values['equation_sex'], values['allergens'], values['conditions']))
            cur.execute("""INSERT INTO dietitian_patient_assignments (dietitian_id, patient_id)
                           VALUES (%s,%s)""", (user['id'], patient_id))
            cur.execute("""INSERT INTO patient_invites (patient_id, token_hash, expires_at, sent)
                           VALUES (%s,%s,%s,FALSE)""", (patient_id, token_hash, expires_at))
    # The transaction has committed and the connection is closed. Only now is the email sent.
    sent = deliver_invite(patient_id, token, to=email, patient_name=full_name, dietitian_name=user['full_name'])
    status_now = invite_status(expires_at=expires_at, sent=sent, accepted_at=None,
                               now=datetime.now(timezone.utc))
    return CreatedPatientOut(patient_id=patient_id, patient_number=patient_number, full_name=full_name,
                             email=email, invite_status=status_now)


class InviteResendPayload(EmailPayload):
    """Optional new email. Omit it to resend to the address already on the account."""
    model_config = ConfigDict(extra='forbid')
    email: EmailStr | None = None


class InviteResendOut(BaseModel):
    patient_id: UUID
    email: str
    invite_status: InviteStatus | None


@router.post('/assigned/{patient_id}/invite', response_model=InviteResendOut)
def send_patient_invite(patient_id: UUID, payload: InviteResendPayload,
                        user: dict = Depends(require_roles('dietitian'))):
    # Replaces the invite token, so an earlier link stops working. Never changes a password the patient chose.
    token, token_hash = new_invite_token()
    expires_at = invite_expiry()
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient not found')
            cur.execute("SELECT accepted_at FROM patient_invites WHERE patient_id=%s FOR UPDATE", (patient_id,))
            invite = cur.fetchone()
            if invite is None:
                raise HTTPException(status.HTTP_409_CONFLICT, 'This patient has no invite to send')
            if invite['accepted_at'] is not None:
                raise HTTPException(status.HTTP_409_CONFLICT, 'This patient has already set a password')
            if payload.email is not None:
                new_email = str(payload.email).strip().lower()
                try:
                    cur.execute("UPDATE auth_users SET email=%s WHERE id=%s AND role='patient'",
                                (new_email, patient_id))
                except UniqueViolation:
                    raise HTTPException(status.HTTP_409_CONFLICT, 'An account with that email already exists')
            cur.execute("SELECT full_name, email FROM auth_users WHERE id=%s", (patient_id,))
            patient = cur.fetchone()
            cur.execute("""UPDATE patient_invites SET token_hash=%s, expires_at=%s, sent=FALSE, updated_at=NOW()
                           WHERE patient_id=%s""", (token_hash, expires_at, patient_id))
    sent = deliver_invite(patient_id, token, to=patient['email'], patient_name=patient['full_name'],
                          dietitian_name=user['full_name'])
    status_now = invite_status(expires_at=expires_at, sent=sent, accepted_at=None,
                               now=datetime.now(timezone.utc))
    return InviteResendOut(patient_id=patient_id, email=patient['email'], invite_status=status_now)


# KAN-92: food preferences and daily budget. The table is in patient_preferences_schema.sql.
DietCode = Literal['no_restriction', 'vegetarian', 'no_beef', 'no_fish']
FOOD_LIST_MAX_ITEMS = 30
FOOD_ITEM_MAX_LENGTH = 50


def _food_key(name: str) -> str:
    """Ignores capitals and extra spaces, so 'Pork ' and 'pork' count as the same food."""
    return ' '.join(name.split()).casefold()


def _clean_food_list(items: list[str] | None, label: str) -> list[str]:
    if items is None:
        return []
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in items:
        name = check_storable_text(raw).strip()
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


class FoodPreferencesPayload(BaseModel):
    """PUT replaces the whole record, so every field is required. Null or an empty list is allowed.

    expected_updated_at is the updated_at the form was opened with, or null when nothing was saved yet."""
    model_config = ConfigDict(extra='forbid')
    diet_type: DietCode | None
    liked_foods: list[str] | None
    disliked_foods: list[str] | None
    daily_budget_pkr: int | None = Field(ge=200, le=10000)
    expected_updated_at: AwareDatetime | None

    @model_validator(mode='after')
    def check_lists(self):
        liked = _clean_food_list(self.liked_foods, 'Liked foods')
        disliked = _clean_food_list(self.disliked_foods, 'Disliked foods')
        overlap = {_food_key(f) for f in liked} & {_food_key(f) for f in disliked}
        if overlap:
            raise ValueError('The same food cannot be both liked and disliked')
        self.liked_foods = liked
        self.disliked_foods = disliked
        return self


class FoodPreferencesOut(BaseModel):
    patient_id: UUID | None = None
    diet_type: str | None = None
    liked_foods: list[str] = []
    disliked_foods: list[str] = []
    daily_budget_pkr: int | None = None
    updated_at: datetime | None = None


_SELECT_PREFERENCES = """SELECT patient_id, diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_at
                         FROM patient_food_preferences WHERE patient_id=%s"""

# Both statements return no row when the record is not the one the form was opened with.
# The check and the write are one statement, so two saves at the same moment cannot both pass.
_INSERT_PREFERENCES = """INSERT INTO patient_food_preferences
                  (patient_id, diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_by, updated_at)
                VALUES (%(patient_id)s, %(diet_type)s, %(liked_foods)s::text[], %(disliked_foods)s::text[],
                        %(daily_budget_pkr)s, %(updated_by)s, NOW())
                ON CONFLICT (patient_id) DO NOTHING
                RETURNING patient_id, diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_at"""

_UPDATE_PREFERENCES = """UPDATE patient_food_preferences SET
                  diet_type=%(diet_type)s,
                  liked_foods=%(liked_foods)s::text[],
                  disliked_foods=%(disliked_foods)s::text[],
                  daily_budget_pkr=%(daily_budget_pkr)s,
                  updated_by=%(updated_by)s,
                  updated_at=NOW()
                WHERE patient_id=%(patient_id)s AND updated_at=%(expected_updated_at)s
                RETURNING patient_id, diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_at"""


def _read_preferences(patient_id: UUID) -> dict:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_PREFERENCES, (patient_id,))
            row = cur.fetchone()
    # Nothing saved yet: 200 with empty values, not 404.
    return row if row is not None else {'patient_id': None}


def _write_preferences(patient_id: UUID, payload: FoodPreferencesPayload, saved_by: UUID) -> dict:
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            sql = _INSERT_PREFERENCES if payload.expected_updated_at is None else _UPDATE_PREFERENCES
            cur.execute(sql, {**payload.model_dump(), 'patient_id': patient_id, 'updated_by': saved_by})
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'These food preferences have changed since you opened them')
    return row


@router.get('/me/preferences', response_model=FoodPreferencesOut)
def get_my_preferences(user: dict = Depends(require_roles('patient'))):
    return _read_preferences(user['id'])


@router.put('/me/preferences', response_model=FoodPreferencesOut)
def save_my_preferences(payload: FoodPreferencesPayload, user: dict = Depends(require_roles('patient'))):
    return _write_preferences(user['id'], payload, user['id'])


@router.get('/assigned/{patient_id}/preferences', response_model=FoodPreferencesOut)
def get_assigned_preferences(patient_id: UUID, user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient not found')
    return _read_preferences(patient_id)


@router.put('/assigned/{patient_id}/preferences', response_model=FoodPreferencesOut)
def save_assigned_preferences(patient_id: UUID, payload: FoodPreferencesPayload,
                              user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient not found')
    return _write_preferences(patient_id, payload, user['id'])
