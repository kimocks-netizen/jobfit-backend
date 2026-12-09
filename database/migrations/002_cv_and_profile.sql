-- 002_cv_and_profile.sql

CREATE TABLE user_profiles (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    job_titles          TEXT[] NOT NULL DEFAULT '{}',
    skills              TEXT[] NOT NULL DEFAULT '{}',
    certifications      TEXT[] NOT NULL DEFAULT '{}',
    years_experience    INTEGER,
    seniority_level     TEXT CHECK (seniority_level IN ('junior', 'mid', 'senior', 'lead')),
    preferred_locations TEXT[] NOT NULL DEFAULT '{}',
    work_modes          TEXT[] NOT NULL DEFAULT '{}',
    min_salary_zar      INTEGER,
    min_salary_usd      INTEGER,
    avoid_keywords      TEXT[] NOT NULL DEFAULT '{}',
    summary             TEXT,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE cv_documents (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name           TEXT NOT NULL,
    file_size_bytes     INTEGER NOT NULL,
    s3_key              TEXT NOT NULL,
    cv_content          TEXT,
    status              TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived')),
    kb_sync_status      TEXT NOT NULL DEFAULT 'pending' CHECK (kb_sync_status IN ('pending', 'synced', 'failed')),
    kb_synced_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cv_documents_user_id ON cv_documents(user_id);
CREATE INDEX idx_cv_documents_status ON cv_documents(user_id, status);
