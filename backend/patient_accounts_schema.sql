-- Dietitian-created patient accounts, patient numbers and forced first-login password change.
-- Safe to run repeatedly: additive only. No tables, rows or data are dropped or rewritten,
-- and existing patient numbers are never changed.
-- Run once with no concurrent sign-ups (see init_patient_accounts_db.py).

ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS patient_number INTEGER;
ALTER TABLE auth_users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE;

CREATE SEQUENCE IF NOT EXISTS patient_number_seq AS INTEGER START 1 MINVALUE 1;

-- Backfill existing patients that have no number, oldest account first (created_at, then id).
-- Numbers continue after the highest number already in use.
WITH base AS (
    SELECT COALESCE(MAX(patient_number), 0) AS start FROM auth_users
), ordered AS (
    SELECT id, ROW_NUMBER() OVER (ORDER BY created_at, id) AS rn
    FROM auth_users
    WHERE role = 'patient' AND patient_number IS NULL
)
UPDATE auth_users u
SET patient_number = base.start + ordered.rn
FROM ordered, base
WHERE u.id = ordered.id;

-- Move the sequence forward past the highest issued number. Never moves it backwards,
-- so a number that was issued and later removed cannot be reused.
SELECT setval('patient_number_seq', m, TRUE)
FROM (SELECT COALESCE(MAX(patient_number), 0) AS m FROM auth_users) AS s
WHERE s.m >= (SELECT last_value FROM patient_number_seq) AND s.m > 0;

CREATE UNIQUE INDEX IF NOT EXISTS auth_users_patient_number_unique
    ON auth_users (patient_number) WHERE patient_number IS NOT NULL;

-- Patients always have a patient number; other roles never do.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'auth_users_patient_number_role_check') THEN
        ALTER TABLE auth_users ADD CONSTRAINT auth_users_patient_number_role_check
            CHECK ((role = 'patient') = (patient_number IS NOT NULL)) NOT VALID;
    END IF;
END $$;
ALTER TABLE auth_users VALIDATE CONSTRAINT auth_users_patient_number_role_check;
