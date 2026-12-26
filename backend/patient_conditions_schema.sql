-- KAN-88: allergen and condition code lists on patient profiles.
-- Additive only: no tables, rows or existing columns are dropped or rewritten.
-- Safe to run repeatedly. The free-text columns allergies and medical_conditions stay, and mean "Other".

ALTER TABLE patient_profiles ADD COLUMN IF NOT EXISTS allergens TEXT[] NOT NULL DEFAULT '{}';
ALTER TABLE patient_profiles ADD COLUMN IF NOT EXISTS conditions TEXT[] NOT NULL DEFAULT '{}';

-- Only the known codes are allowed. A new code needs a new migration that extends these lists.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'patient_profiles_allergens_codes') THEN
        ALTER TABLE patient_profiles ADD CONSTRAINT patient_profiles_allergens_codes
            CHECK (allergens <@ ARRAY['peanuts', 'tree_nuts', 'milk', 'eggs', 'wheat', 'fish', 'shellfish', 'sesame']::TEXT[]);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'patient_profiles_conditions_codes') THEN
        ALTER TABLE patient_profiles ADD CONSTRAINT patient_profiles_conditions_codes
            CHECK (conditions <@ ARRAY['high_blood_pressure', 'type_2_diabetes', 'high_cholesterol']::TEXT[]);
    END IF;
END $$;
