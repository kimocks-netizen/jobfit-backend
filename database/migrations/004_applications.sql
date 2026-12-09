-- 004_applications.sql

CREATE TABLE applications (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id              TEXT REFERENCES jobs(id) ON DELETE SET NULL,
    job_title           TEXT NOT NULL,
    company             TEXT NOT NULL,
    apply_url           TEXT,
    status              TEXT NOT NULL DEFAULT 'applied' CHECK (status IN ('applied', 'interview', 'offer', 'rejected', 'withdrawn')),
    applied_date        DATE NOT NULL,
    follow_up_date      DATE,
    tailored_cv_id      TEXT,
    notes               TEXT,
    outcome             TEXT,
    salary_offered      NUMERIC,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE tailored_cvs (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_id              TEXT REFERENCES jobs(id) ON DELETE SET NULL,
    job_title           TEXT,
    company             TEXT,
    cv_content          TEXT NOT NULL,
    gaps_identified     TEXT[] NOT NULL DEFAULT '{}',
    keywords_added      TEXT[] NOT NULL DEFAULT '{}',
    model_used          TEXT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_applications_user_id ON applications(user_id);
CREATE INDEX idx_applications_status ON applications(user_id, status);
CREATE INDEX idx_tailored_cvs_user_id ON tailored_cvs(user_id);
