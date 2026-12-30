"""KAN-96: recipe management API.

Admins create and edit recipes. Admins and dietitians read them. Patients have no access.
Nutrients are per serving. A missing nutrient or an unchecked allergen list is stored and returned as null.
"""
import math
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row

from auth import require_roles
from database import connect
from patients import AllergenCode
from validation import SafeRoute, check_storable_text

router = APIRouter(prefix='/recipes', tags=['Recipes'], route_class=SafeRoute)

Unit = Literal['g', 'ml', 'piece']
MealType = Literal['breakfast', 'lunch', 'dinner', 'snack']
# What the dish contains, matched to a patient's diet by the meal planner.
RecipeDiet = Literal['vegetarian', 'beef', 'fish', 'other_meat']
# KAN-117. Keep these in step with recipe_planning_schema.sql.
PLANNING_FIELDS = ('meal_type', 'diet_type', 'cost_per_serving_pkr')
NUTRIENTS = ('calories_kcal', 'protein_g', 'carbs_g', 'fat_g', 'salt_g', 'free_sugars_g', 'saturated_fat_g')
RECIPE_COLUMNS = """id, name, servings, status, calories_kcal, protein_g, carbs_g, fat_g,
                    salt_g, free_sugars_g, saturated_fat_g, meal_type, diet_type, cost_per_serving_pkr,
                    created_at, updated_at"""


def _collapse_name(value: str, label: str, max_length: int) -> str:
    """Trims and collapses inner spaces, so 'Chana   Chaat ' is saved as 'Chana Chaat'."""
    cleaned = ' '.join(check_storable_text(value).split())
    if not cleaned:
        raise ValueError(f'{label} cannot be blank')
    if len(cleaned) > max_length:
        raise ValueError(f'{label} must be {max_length} characters or fewer')
    return cleaned


def _finite_or_marker(value):
    """NaN and Infinity cannot be echoed back in a 422 response (the JSON encoder rejects them), so they
    are replaced by a text marker that fails as an ordinary invalid number."""
    if isinstance(value, float) and not math.isfinite(value):
        return 'not a finite number'
    return value


FiniteNumber = Annotated[float, BeforeValidator(_finite_or_marker)]
OptionalNumber = Annotated[float | None, BeforeValidator(_finite_or_marker)]


def _at_most_two_decimals(value: float | None) -> float | None:
    if value is not None and round(value, 2) != value:
        raise ValueError('Use at most 2 decimal places')
    return value


class IngredientIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str
    amount: FiniteNumber = Field(gt=0, le=10000)
    unit: Unit
    # None means allergens were not checked. An empty list means checked, with none found.
    allergens: list[AllergenCode] | None = None

    @field_validator('name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _collapse_name(value, 'Ingredient name', 80)

    @field_validator('amount')
    @classmethod
    def amount_decimals(cls, value: float) -> float:
        return _at_most_two_decimals(value)

    @field_validator('allergens')
    @classmethod
    def remove_duplicates(cls, value):
        return None if value is None else list(dict.fromkeys(value))


class RecipeIn(BaseModel):
    """Create and replace both use this body. The status is never set here: new recipes are draft."""
    model_config = ConfigDict(extra='forbid')
    name: str
    servings: int = Field(ge=1, le=50)
    # Per serving. Omitted or null means unknown, never 0.
    calories_kcal: OptionalNumber = Field(default=None, ge=0, le=5000)
    protein_g: OptionalNumber = Field(default=None, ge=0, le=500)
    carbs_g: OptionalNumber = Field(default=None, ge=0, le=500)
    fat_g: OptionalNumber = Field(default=None, ge=0, le=500)
    salt_g: OptionalNumber = Field(default=None, ge=0, le=50)
    free_sugars_g: OptionalNumber = Field(default=None, ge=0, le=500)
    saturated_fat_g: OptionalNumber = Field(default=None, ge=0, le=500)
    # For the meal planner. On update, a field that is left out keeps its stored value; null clears it.
    meal_type: MealType | None = None
    diet_type: RecipeDiet | None = None
    cost_per_serving_pkr: Annotated[int | None, BeforeValidator(_finite_or_marker)] = Field(default=None, ge=1, le=10000)
    ingredients: list[IngredientIn] = Field(min_length=1, max_length=50)

    @field_validator('name')
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _collapse_name(value, 'Recipe name', 120)

    @field_validator(*NUTRIENTS)
    @classmethod
    def nutrient_decimals(cls, value):
        return _at_most_two_decimals(value)


class IngredientOut(BaseModel):
    position: int
    name: str
    amount: float
    unit: str
    allergens: list[str] | None = None


class RecipeOut(BaseModel):
    id: UUID
    name: str
    servings: int
    status: str
    calories_kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    salt_g: float | None = None
    free_sugars_g: float | None = None
    saturated_fat_g: float | None = None
    meal_type: str | None = None
    diet_type: str | None = None
    cost_per_serving_pkr: int | None = None
    created_at: datetime
    updated_at: datetime
    ingredients: list[IngredientOut]


_INSERT_RECIPE = f"""INSERT INTO recipes
        (id, name, servings, status, calories_kcal, protein_g, carbs_g, fat_g,
         salt_g, free_sugars_g, saturated_fat_g, meal_type, diet_type, cost_per_serving_pkr,
         created_at, updated_at)
    VALUES (%s, %s, %s, 'draft', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
    RETURNING {RECIPE_COLUMNS}"""

# Editing always sets status to draft, so an approved recipe goes back to draft when it is changed.
_UPDATE_RECIPE = f"""UPDATE recipes SET name=%s, servings=%s, status='draft',
        calories_kcal=%s, protein_g=%s, carbs_g=%s, fat_g=%s,
        salt_g=%s, free_sugars_g=%s, saturated_fat_g=%s,
        meal_type=CASE WHEN %s THEN %s::text ELSE meal_type END,
        diet_type=CASE WHEN %s THEN %s::text ELSE diet_type END,
        cost_per_serving_pkr=CASE WHEN %s THEN %s::integer ELSE cost_per_serving_pkr END,
        updated_at=NOW()
    WHERE id=%s
    RETURNING {RECIPE_COLUMNS}"""

_INSERT_INGREDIENT = """INSERT INTO recipe_ingredients (id, recipe_id, position, name, amount, unit, allergens)
    VALUES (%s, %s, %s, %s, %s, %s, %s::text[])"""


def _recipe_values(payload: RecipeIn) -> tuple:
    return (payload.name, payload.servings, *(getattr(payload, field) for field in NUTRIENTS))


def _planning_update_values(payload: RecipeIn) -> tuple:
    """For each planning field: was it sent, and its value. The recipe form does not send them yet,
    so saving from the form must not wipe what an import filled in."""
    return tuple(part for field in PLANNING_FIELDS
                 for part in (field in payload.model_fields_set, getattr(payload, field)))


def _write_ingredients(cur, recipe_id: UUID, items: list[IngredientIn]) -> list[dict]:
    """The server sets position from the list order, starting at 0."""
    written = []
    for position, item in enumerate(items):
        cur.execute(_INSERT_INGREDIENT, (uuid4(), recipe_id, position, item.name, item.amount, item.unit, item.allergens))
        written.append({'position': position, 'name': item.name, 'amount': item.amount,
                        'unit': item.unit, 'allergens': item.allergens})
    return written


def _load_ingredients(cur, recipe_ids: list[UUID]) -> dict[UUID, list[dict]]:
    if not recipe_ids:
        return {}
    cur.execute("""SELECT recipe_id, position, name, amount, unit, allergens
                   FROM recipe_ingredients WHERE recipe_id = ANY(%s::uuid[])
                   ORDER BY recipe_id, position""", (recipe_ids,))
    grouped: dict[UUID, list[dict]] = {}
    for row in cur.fetchall():
        grouped.setdefault(row['recipe_id'], []).append({
            'position': row['position'], 'name': row['name'], 'amount': row['amount'],
            'unit': row['unit'], 'allergens': row['allergens'],
        })
    return grouped


@router.post('', response_model=RecipeOut, status_code=status.HTTP_201_CREATED)
def create_recipe(payload: RecipeIn, user: dict = Depends(require_roles('admin'))):
    recipe_id = uuid4()
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            try:
                cur.execute(_INSERT_RECIPE, (recipe_id, *_recipe_values(payload),
                                             *(getattr(payload, field) for field in PLANNING_FIELDS)))
            except UniqueViolation:
                raise HTTPException(status.HTTP_409_CONFLICT, 'A recipe with that name already exists')
            row = cur.fetchone()
            ingredients = _write_ingredients(cur, recipe_id, payload.ingredients)
    return {**row, 'ingredients': ingredients}


@router.put('/{recipe_id}', response_model=RecipeOut)
def replace_recipe(recipe_id: UUID, payload: RecipeIn, user: dict = Depends(require_roles('admin'))):
    # One transaction: the recipe and its whole ingredient list are replaced together.
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            try:
                cur.execute(_UPDATE_RECIPE, (*_recipe_values(payload), *_planning_update_values(payload), recipe_id))
            except UniqueViolation:
                raise HTTPException(status.HTTP_409_CONFLICT, 'A recipe with that name already exists')
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Recipe not found')
            cur.execute('DELETE FROM recipe_ingredients WHERE recipe_id=%s', (recipe_id,))
            ingredients = _write_ingredients(cur, recipe_id, payload.ingredients)
    return {**row, 'ingredients': ingredients}


@router.get('', response_model=list[RecipeOut])
def list_recipes(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=2**63 - 1),  # PostgreSQL bigint
                 user: dict = Depends(require_roles('admin', 'dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(f'SELECT {RECIPE_COLUMNS} FROM recipes ORDER BY name, id LIMIT %s OFFSET %s', (limit, offset))
            rows = cur.fetchall()
            ingredients = _load_ingredients(cur, [row['id'] for row in rows])
    return [{**row, 'ingredients': ingredients.get(row['id'], [])} for row in rows]


@router.get('/{recipe_id}', response_model=RecipeOut)
def get_recipe(recipe_id: UUID, user: dict = Depends(require_roles('admin', 'dietitian'))):
    with connect() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(f'SELECT {RECIPE_COLUMNS} FROM recipes WHERE id=%s', (recipe_id,))
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, 'Recipe not found')
            ingredients = _load_ingredients(cur, [recipe_id])
    return {**row, 'ingredients': ingredients.get(recipe_id, [])}
