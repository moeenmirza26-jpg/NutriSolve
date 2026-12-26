-- KAN-92: food preferences and daily budget for each patient.
-- Additive only: creates a new table, drops and rewrites nothing.
-- Safe to run repeatedly.

CREATE TABLE IF NOT EXISTS patient_food_preferences (
    patient_id UUID PRIMARY KEY REFERENCES auth_users(id) ON DELETE CASCADE,
    diet_type TEXT,
    liked_foods TEXT[] NOT NULL DEFAULT '{}',
    disliked_foods TEXT[] NOT NULL DEFAULT '{}',
    daily_budget_pkr INTEGER,
    updated_by UUID REFERENCES auth_users(id) ON DELETE SET NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'patient_food_preferences_diet_type') THEN
        ALTER TABLE patient_food_preferences ADD CONSTRAINT patient_food_preferences_diet_type
            CHECK (diet_type IS NULL OR diet_type IN ('no_restriction', 'vegetarian', 'no_beef', 'no_fish'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'patient_food_preferences_budget_range') THEN
        ALTER TABLE patient_food_preferences ADD CONSTRAINT patient_food_preferences_budget_range
            CHECK (daily_budget_pkr IS NULL OR daily_budget_pkr BETWEEN 200 AND 10000);
    END IF;
END $$;
