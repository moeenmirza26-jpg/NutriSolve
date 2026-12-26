"""NutriSolve Sprint 1 patient profile API (synthetic data only).

Patient self-service profile CRUD and assigned-dietitian read access.
No patient directory or appointment mechanism is exposed to untrusted users.
A production health-data system needs clinical privacy/security review.
"""
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from auth import EmailPayload, current_user, generate_temporary_password, hash_password, require_roles
from database import connect

router = APIRouter(prefix='/patients', tags=['Patient Profiles'])

class ProfilePayload(BaseModel):
    model_config = ConfigDict(extra='forbid')
    # KAN-44: all fields are required on write. Allergies and medical conditions
    # must be answered explicitly (enter "None" if there are none).
    date_of_birth: date
    height_cm: Decimal = Field(ge=50, le=250, max_digits=5, decimal_places=1)
    weight_kg: Decimal = Field(ge=10, le=400, max_digits=5, decimal_places=1)
    activity_level: str
    dietary_goal: str
    allergies: str = Field(min_length=1, max_length=2000)
    medical_conditions: str = Field(min_length=1, max_length=2000)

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

    @field_validator('allergies', 'medical_conditions')
    @classmethod
    def require_explicit_answer(cls, value: str):
        value = value.strip()
        if not value:
            raise ValueError('Enter "None" if there are none')
        return value

    @field_validator('dietary_goal')
    @classmethod
    def validate_goal(cls, value):
        choices = {'maintenance', 'weight_loss', 'weight_gain', 'general_health'}
        if value not in choices:
            raise ValueError(f'Dietary goal must be one of: {", ".join(sorted(choices))}')
        return value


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


class AssignedPatientOut(ProfileOut):
    full_name: str
    patient_number: int


_FIELDS = ('date_of_birth', 'height_cm', 'weight_kg', 'activity_level',
           'dietary_goal', 'allergies', 'medical_conditions')


def _load_profile(user_id: UUID):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('''SELECT user_id, date_of_birth, height_cm, weight_kg,
                                  activity_level, dietary_goal, allergies, medical_conditions
                           FROM patient_profiles WHERE user_id=%s''', (user_id,))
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
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('''INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (user_id) DO UPDATE SET
                 date_of_birth=EXCLUDED.date_of_birth,
                 height_cm=EXCLUDED.height_cm,
                 weight_kg=EXCLUDED.weight_kg,
                 activity_level=EXCLUDED.activity_level,
                 dietary_goal=EXCLUDED.dietary_goal,
                 allergies=EXCLUDED.allergies,
                 medical_conditions=EXCLUDED.medical_conditions,
                 updated_at=NOW()
                RETURNING user_id, date_of_birth, height_cm, weight_kg,
                          activity_level, dietary_goal, allergies, medical_conditions''',
                (user['id'], *(values[field] for field in _FIELDS)))
            return cur.fetchone()


@router.get('/assigned', response_model=list[AssignedPatientOut])
def list_assigned_patient_profiles(user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('''SELECT p.user_id, u.full_name, u.patient_number, p.date_of_birth, p.height_cm, p.weight_kg,
                                  p.activity_level, p.dietary_goal, p.allergies, p.medical_conditions
                           FROM patient_profiles p
                           JOIN auth_users u ON u.id=p.user_id
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           WHERE a.dietitian_id=%s
                           ORDER BY p.updated_at DESC''', (user['id'],))
            return cur.fetchall()


@router.get('/assigned/{patient_id}', response_model=AssignedPatientOut)
def get_assigned_patient_profile(patient_id: UUID, user: dict = Depends(require_roles('dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('''SELECT p.user_id, u.full_name, u.patient_number, p.date_of_birth, p.height_cm, p.weight_kg,
                                  p.activity_level, p.dietary_goal, p.allergies, p.medical_conditions
                           FROM patient_profiles p
                           JOIN auth_users u ON u.id=p.user_id
                           JOIN dietitian_patient_assignments a ON a.patient_id=p.user_id
                           WHERE a.dietitian_id=%s AND p.user_id=%s''',
                        (user['id'], patient_id))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
    return row


_RETURNING = '''RETURNING user_id, date_of_birth, height_cm, weight_kg,
                          activity_level, dietary_goal, allergies, medical_conditions'''


def _is_assigned_patient(cur, dietitian_id: UUID, patient_id: UUID) -> bool:
    cur.execute('''SELECT 1 FROM dietitian_patient_assignments a
                   JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                   JOIN auth_users p ON p.id=a.patient_id AND p.role='patient' AND p.is_active
                   WHERE a.dietitian_id=%s AND a.patient_id=%s''', (dietitian_id, patient_id))
    return cur.fetchone() is not None


@router.post('/assigned/{patient_id}', response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
def create_assigned_patient_profile(patient_id: UUID, payload: ProfilePayload,
                                    user: dict = Depends(require_roles('dietitian'))):
    values = payload.model_dump()
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            cur.execute(f'''INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (user_id) DO NOTHING
                {_RETURNING}''',
                (patient_id, *(values[field] for field in _FIELDS)))
            row = cur.fetchone()
    if row is None:
        raise HTTPException(status.HTTP_409_CONFLICT, 'Patient profile already exists; use PUT to update it')
    return row


@router.put('/assigned/{patient_id}', response_model=ProfileOut)
def update_assigned_patient_profile(patient_id: UUID, payload: ProfilePayload,
                                    user: dict = Depends(require_roles('dietitian'))):
    values = payload.model_dump()
    assignments = ', '.join(f'{field}=%s' for field in _FIELDS)
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            if not _is_assigned_patient(cur, user['id'], patient_id):
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Patient profile not found')
            cur.execute(f'''UPDATE patient_profiles SET {assignments}, updated_at=NOW()
                            WHERE user_id=%s
                            {_RETURNING}''',
                        (*(values[field] for field in _FIELDS), patient_id))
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
            cur.execute('''SELECT a.patient_id, u.full_name, u.patient_number, (p.user_id IS NOT NULL) AS has_profile
                           FROM dietitian_patient_assignments a
                           JOIN auth_users d ON d.id=a.dietitian_id AND d.role='dietitian' AND d.is_active
                           JOIN auth_users u ON u.id=a.patient_id AND u.role='patient' AND u.is_active
                           LEFT JOIN patient_profiles p ON p.user_id=a.patient_id
                           WHERE a.dietitian_id=%s
                           ORDER BY u.full_name''', (user['id'],))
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
                cur.execute('''INSERT INTO auth_users
                                   (id, full_name, email, password_hash, role, patient_number, must_change_password)
                               VALUES (%s,%s,%s,%s,'patient',nextval('patient_number_seq'),TRUE)
                               RETURNING patient_number''',
                            (patient_id, full_name, email, hash_password(temporary_password)))
            except UniqueViolation:
                raise HTTPException(status.HTTP_409_CONFLICT, 'An account with that email already exists')
            patient_number = cur.fetchone()['patient_number']
            cur.execute('''INSERT INTO patient_profiles
                (user_id, date_of_birth, height_cm, weight_kg, activity_level,
                 dietary_goal, allergies, medical_conditions)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)''',
                (patient_id, *(values[field] for field in _FIELDS)))
            cur.execute('''INSERT INTO dietitian_patient_assignments (dietitian_id, patient_id)
                           VALUES (%s,%s)''', (user['id'], patient_id))
    return CreatedPatientOut(patient_id=patient_id, patient_number=patient_number, full_name=full_name,
                             email=email, temporary_password=temporary_password)
