# NutriSolve — Sprint 1 Nutrition Implementation

**Team Member:** Shah Muddassar  
**Role:** Nutrition Calculation Developer  
**Sprint:** Sprint 1 — Foundation & Core Architecture  
**GitHub Branch:** `development/muddassar`

## 1. Overview

Sprint 1 included the development of NutriSolve's initial nutritional requirement calculations.

The implementation provides estimates of daily energy requirements and age-based nutritional references to support future personalized meal planning.

The original source code was integrated into the shared repository through Pull Request #3.

This document records Muddassar's assigned Sprint 1 responsibilities and the related implementation files.

## 2. Assigned Jira Tasks

| Jira ID | Description | Recorded Status |
|---|---|---|
| KAN-62 | Prepare referenced age-based nutrient ranges | Done |
| KAN-63 | Prototype energy requirement calculation with test cases | Done |

**Parent User Stories:**

- PB-017 / KAN-25 — Age-Based Nutrition
- PB-018 / KAN-26 — Daily Calorie Calculator

## 3. Nutrition Calculation Module

The nutrition module is implemented in:

`backend/nutrition.py`

Related automated tests are located in:

`backend/tests/test_nutrition.py`

The module calculates estimated nutritional requirements using patient-specific inputs.

## 4. Energy Requirement Calculation

**Related Jira Task:** KAN-63

NutriSolve uses the Mifflin–St Jeor equation to estimate resting metabolic rate.

### Male

RMR = (10 × weight in kg) + (6.25 × height in cm) − (5 × age) + 5

### Female

RMR = (10 × weight in kg) + (6.25 × height in cm) − (5 × age) − 161

Estimated daily maintenance calories are calculated using an activity multiplier.

**Estimated Maintenance Calories = RMR × Activity Factor**

These values are estimates rather than individualized clinical prescriptions.

## 5. Age-Based Nutrition References

**Related Jira Task:** KAN-62

The nutrition module incorporates adult age-based reference ranges and input validation.

The initial implementation supports adults within a documented age range.

Nutritional calculations consider supported patient characteristics and documented reference values.

## 6. Macronutrient References

The initial calculator uses adult Acceptable Macronutrient Distribution Ranges (AMDR).

| Nutrient | Reference Range |
|---|---|
| Carbohydrates | 45–65% of total energy |
| Protein | 10–35% of total energy |
| Fat | 20–35% of total energy |

Macronutrient ranges can be converted into approximate grams using energy conversion factors.

These are general reference ranges and do not represent a complete disease-specific meal prescription.

## 7. Testing

Automated nutrition tests are maintained in:

`backend/tests/test_nutrition.py`

Relevant test scenarios include:

- Energy calculation accuracy.
- Activity multiplier behavior.
- Supported age boundaries.
- Invalid input handling.
- Macronutrient reference calculations.

The tests should be executed and their actual results recorded before final acceptance.

## 8. Known Limitations

- The calculator estimates maintenance energy requirements.
- Weight-loss and weight-gain calorie adjustments are not yet implemented.
- Condition-specific nutritional restrictions require further development.
- Clinical meal-plan optimization has not yet been implemented.
- The calculation module requires continued validation against authoritative nutritional references.

## 9. GitHub Evidence

The original Sprint 1 nutrition code was included in the shared implementation history.

This documentation commit records Muddassar's assigned responsibilities and the existing implementation.

It does not alter the authorship of the original source-code commits.

## 10. Conclusion

The Sprint 1 nutrition module established the foundation for calculating energy and macronutrient requirements.

This work supports NutriSolve's future meal-planning and nutritional optimization features.