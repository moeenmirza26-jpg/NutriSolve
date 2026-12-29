"""Synthetic-data adult nutrition reference calculator (PB-017/PB-018).

Not for diagnosis, prescription, children, pregnancy, lactation or medical conditions.
Mifflin-St Jeor (1990), adult AMDR reference ranges (US DGA 2020-25).
"""
from math import floor
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from auth import require_roles
from validation import SafeRoute

router = APIRouter(prefix='/nutrition', tags=['Nutrition Calculator'], route_class=SafeRoute)
ACTIVITY_FACTORS = {'sedentary': 1.2, 'light': 1.375, 'moderate': 1.55, 'active': 1.725, 'very_active': 1.9}

class NutritionInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    age: int = Field(ge=19, le=78)
    weight_kg: float = Field(gt=0, ge=20, le=300, allow_inf_nan=False)
    height_cm: float = Field(gt=0, ge=100, le=230, allow_inf_nan=False)
    equation_sex: Literal['male', 'female']
    activity_level: Literal['sedentary', 'light', 'moderate', 'active', 'very_active']

class RangeOut(BaseModel):
    minimum_g: float
    maximum_g: float

class NutritionOut(BaseModel):
    age_group: str
    resting_energy_kcal: int
    maintenance_energy_kcal: int
    activity_multiplier: float
    carbohydrates: RangeOut
    protein: RangeOut
    fat: RangeOut
    fiber_reference_g: float
    carbohydrate_rda_g: int
    protein_rda_g: int
    warning: str


def calculate(payload: NutritionInput) -> NutritionOut:
    """Give independent AMDR ranges; min/max aren't a simultaneous meal plan."""
    bmr = 10 * payload.weight_kg + 6.25 * payload.height_cm - 5 * payload.age + (5 if payload.equation_sex == 'male' else -161)
    multiplier = ACTIVITY_FACTORS[payload.activity_level]
    energy = floor(bmr * multiplier + 0.5)
    def macro(low, high, kcal_per_g):
        return RangeOut(minimum_g=round(energy * low / kcal_per_g, 1), maximum_g=round(energy * high / kcal_per_g, 1))
    group = '19–30' if payload.age <= 30 else ('31–50' if payload.age <= 50 else '51–78 (reference group 51+)')
    return NutritionOut(
        age_group=group, resting_energy_kcal=round(bmr), maintenance_energy_kcal=energy,
        activity_multiplier=multiplier, carbohydrates=macro(.45, .65, 4),
        protein=macro(.10, .35, 4), fat=macro(.20, .35, 9),
        fiber_reference_g=round(energy / 1000 * 14, 1),
        carbohydrate_rda_g=130,
        protein_rda_g=56 if payload.equation_sex == 'male' else 46,
        warning=('Educational estimate for synthetic, generally healthy adults only. Activity multipliers are rough assumptions. '
                 'Macronutrient ranges are independent acceptable ranges, not one combined prescription. '
                 'Not suitable for children, pregnancy, lactation or medical conditions; requires professional review.'),
    )

@router.post('/estimate', response_model=NutritionOut)
def estimate(payload: NutritionInput, user: dict = Depends(require_roles('dietitian'))):
    # Explicit user-entered numbers only. No hidden access to unassigned patient records.
    return calculate(payload)
