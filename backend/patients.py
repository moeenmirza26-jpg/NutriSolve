"""NutriSolve Sprint 1 patient profile API (synthetic data only).

Patient self-service profile CRUD and assigned-dietitian read access.
No patient directory or appointment mechanism is exposed to untrusted users.
A production health-data system needs clinical privacy/security review.
"""
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from auth import EmailPayload, current_user, generate_temporary_password, hash_password, require_roles
from database import connect

router = APIRouter(prefix='/patients', tags=['Patient Profiles'])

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
    allergies: str = Field(max_length=2000)
    medical_conditions: str = Field(max_length=2000)
    # KAN-89: coded lists. Omitted on update keeps the stored list; omitted on create stores an empty list.
    allergens: list[AllergenCode] | None = None
    conditions: list[ConditionCode] | None = None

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


class AssignedPatientOut(ProfileOut):
    full_name: str
    patient_number: int


_FIELDS = ('date_of_birth', 'height_cm', 'weight_kg', 'activity_level',
           'dietary_goal', 'allergies', 'medical_conditions')

_SELECT_PROFILE = """SELECT user_id, date_of_birth, height_cm, weight_kg,
                            activity_level, dietary_goal, allergies, medical_conditions,
                            allergens, conditions
                     FROM patient_profiles WHERE user_id=%s"""

_RETURNING = """RETURNING user_id, date_of_birth, height_cm, weight_kg,
                          activity_level, dietary_goal, allergies, medical_conditions,
                          allergens, conditions"""

_SELECT_ASSIGNED = """SELECT p.user_id, u.full_name, u.patient_number, p.date_of_birth, p.height_cm, p.weight_kg,
                              p.activity_level, p.dietary_goal, p.allergies, p.medical_conditions,
                              p.allergens, p.conditions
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


@router.get('/me', response_model=ProfileOut)
def get_my_profile(user: dict = Depends(require_roles('patient'))):
    row = _load_profile(user['id'])
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not created')
    return row


@router.put('/me', response_model=ProfileOut)
def upsert_my_profile(payload: ProfilePayload, user: dict = Depends(require_roles('patient'))):
    values = payload.model_dump()
    # A list left out keeps the stored list on update. On insert, it becomes an empty list.
    sql = """INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))
                ON CONFLICT (user_id) DO UPDATE SET
                 date_of_birth=EXCLUDED.date_of_birth,
                 height_cm=EXCLUDED.height_cm,
                 weight_kg=EXCLUDED.weight_kg,
                 activity_level=EXCLUDED.activity_level,
                 dietary_goal=EXCLUDED.dietary_goal,
                 allergies=EXCLUDED.allergies,
                 medical_conditions=EXCLUDED.medical_conditions,
                 allergens=COALESCE(%s::text[], patient_profiles.allergens),
                 conditions=COALESCE(%s::text[], patient_profiles.conditions),
                 updated_at=NOW()
             """ + _RETURNING
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, (user['id'], *_params(values),
                              values['allergens'], values['conditions'],
                              values['allergens'], values['conditions']))
            return cur.fetchone()


@router.get('/assigned', response_model=list[AssignedPatientOut])
def list_assigned_patient_profiles(user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(_SELECT_ASSIGNED + """
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           WHERE a.dietitian_id=%s
                           ORDER BY p.updated_at DESC""", (user['id'],))
            return cur.fetchall()


@router.get('/assigned/{patient_id}', response_model=AssignedPatientOut)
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
                 dietary_goal, allergies, medical_conditions, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))
                ON CONFLICT (user_id) DO NOTHING
             """ + _RETURNING
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            cur.execute(sql, (patient_id, *_params(values), values['allergens'], values['conditions']))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'Patient profile already exists; use PUT to update it')
    return row


@router.put('/assigned/{patient_id}', response_model=ProfileOut)
def update_assigned_patient_profile(patient_id: UUID, payload: ProfilePayload,
                                    user: dict = Depends(require_roles('dietitian'))):
    values = payload.model_dump()
    assignments = ', '.join(f'{field}=%s' for field in _FIELDS)
    sql = (f"""UPDATE patient_profiles SET {assignments},
                              allergens=COALESCE(%s::text[], allergens),
                              conditions=COALESCE(%s::text[], conditions),
                              updated_at=NOW()
                            WHERE user_id=%s
                            """ + _RETURNING)
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            cur.execute(sql, (*_params(values), values['allergens'], values['conditions'], patient_id))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
    return row


class RosterItem(BaseModel):
    patient_id: UUID
    full_name: str
    patient_number: int
    has_profile: bool


@router.get('/roster', response_model=list[RosterItem])
def list_assigned_roster(user: dict = Depends(require_roles('dietitian'))):
    # Every assigned patient, including those without a profile yet (names only for them).
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute("""SELECT a.patient_id, u.full_name, u.patient_number, (p.user_id IS NOT NULL) AS has_profile
                           FROM dietitian_patient_assignments a
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           JOIN auth_users u ON u.id=a.patient_id AND u.role='patient' AND u.is_active
                           LEFT JOIN patient_profiles p ON p.user_id=a.patient_id
                           WHERE a.dietitian_id=%s
                           ORDER BY u.full_name""", (user['id'],))
            return cur.fetchall()


class CreatePatientAccountPayload(ProfilePayload, EmailPayload):
    full_name: str = Field(min_length=2, max_length=100)


class CreatedPatientOut(BaseModel):
    patient_id: UUID
    patient_number: int
    full_name: str
    email: str
    # Shown once to the dietitian. The patient must change it at first sign-in.
    temporary_password: str


@router.post('/accounts', response_model=CreatedPatientOut, status_code=status.HTTP_201_CREATED)
def create_patient_account(payload: CreatePatientAccountPayload,
                           user: dict = Depends(require_roles('dietitian'))):
    # One transaction: account, profile and assignment to the calling dietitian only.
    # The dietitian cannot choose another dietitian or an existing patient.
    patient_id = uuid4()
    full_name = payload.full_name.strip()
    email = str(payload.email).strip().lower()
    temporary_password = generate_temporary_password()
    values = payload.model_dump()
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            try:
                cur.execute("""INSERT INTO auth_users
                                   (id, full_name, email, password_hash, role, patient_number, must_change_password)
                               VALUES (%s,%s,%s,%s,'patient',nextval('patient_number_seq'),TRUE)
                               RETURNING patient_number""",
                            (patient_id, full_name, email, hash_password(temporary_password)))
            except UniqueViolation:
                raise HTTPException(status.HTTP_409_CONFLICT, 'An account with that email already exists')
            patient_number = cur.fetchone()['patient_number']
            cur.execute("""INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions, allergens, conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,COALESCE(%s::text[], '{}'),COALESCE(%s::text[], '{}'))""",
                (patient_id, *_params(values), values['allergens'], values['conditions']))
            cur.execute("""INSERT INTO dietitian_patient_assignments (dietitian_id, patient_id)
                           VALUES (%s,%s)""", (user['id'], patient_id))
    return CreatedPatientOut(patient_id=patient_id, patient_number=patient_number, full_name=full_name,
                             email=email, temporary_password=temporary_password)
