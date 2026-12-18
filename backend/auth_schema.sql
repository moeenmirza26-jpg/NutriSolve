-- PB-001 / PB-002: account storage for NutriSolve Sprint 1.
-- Safe to run repeatedly. No existing project tables are removed or replaced.
CREATE TABLE IF NOT EXISTS auth_users (
    id UUID PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'patient'
        CHECK (role IN ('patient', 'dietitian', 'admin')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS auth_users_email_ci_unique
    ON auth_users (LOWER(email));
