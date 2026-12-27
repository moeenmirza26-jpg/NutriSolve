-- KAN-106: one invite per patient account, for the first sign-in link.
-- Stores only a SHA-256 hash of the token (64 lowercase hex characters), never the token itself.
-- Additive only: the table is created when missing, and existing data is not changed.
-- Safe to run repeatedly.

CREATE TABLE IF NOT EXISTS patient_invites (
    patient_id  UUID PRIMARY KEY REFERENCES auth_users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE CHECK (token_hash ~ '^[0-9a-f]{64}$'),
    expires_at  TIMESTAMPTZ NOT NULL,
    sent        BOOLEAN NOT NULL DEFAULT FALSE,
    accepted_at TIMESTAMPTZ,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
