-- The sex used by the energy equation (Mifflin-St Jeor), saved on the patient profile.
-- Additive only: no tables, rows or existing columns are dropped or rewritten.
-- Safe to run repeatedly. NULL means not answered yet; it is never guessed.

ALTER TABLE patient_profiles ADD COLUMN IF NOT EXISTS equation_sex TEXT;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'patient_profiles_equation_sex') THEN
        ALTER TABLE patient_profiles ADD CONSTRAINT patient_profiles_equation_sex
            CHECK (equation_sex IN ('male', 'female'));
    END IF;
END $$;
