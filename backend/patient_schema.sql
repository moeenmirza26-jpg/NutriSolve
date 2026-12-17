-- NutriSolve Sprint 1 / PB-005: local prototype with synthetic patient information only.
-- No DROP statements. This migration is intentionally repeatable.
CREATE TABLE IF NOT EXISTS patient_profiles (
    user_id UUID PRIMARY KEY REFERENCES auth_users(id) ON DELETE CASCADE,
    date_of_birth DATE,
    height_cm NUMERIC(5, 1) CHECK (height_cm BETWEEN 50 AND 250),
    weight_kg NUMERIC(5, 1) CHECK (weight_kg BETWEEN 10 AND 400),
    activity_level VARCHAR(20) CHECK (activity_level IN ('sedentary', 'light', 'moderate', 'active', 'very_active')),
    dietary_goal VARCHAR(30) CHECK (dietary_goal IN ('maintenance', 'weight_loss', 'weight_gain', 'general_health')),
    allergies TEXT NOT NULL DEFAULT '',
    medical_conditions TEXT NOT NULL DEFAULT '',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- A dietitian can only access a patient's record if an authorized assignment exists.
-- Assignment creation is intentionally NOT exposed through the public API.
CREATE TABLE IF NOT EXISTS dietitian_patient_assignments (
    dietitian_id UUID NOT NULL REFERENCES auth_users(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES auth_users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (dietitian_id, patient_id),
    CHECK (dietitian_id <> patient_id)
);
CREATE INDEX IF NOT EXISTS idx_dietitian_patient_assignments_patient
    ON dietitian_patient_assignments (patient_id);
