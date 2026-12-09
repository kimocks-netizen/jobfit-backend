-- 003_jobs.sql

CREATE TABLE search_sessions (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query           TEXT,
    location        TEXT,
    work_mode       TEXT,
    time_filter     TEXT DEFAULT 'last_week',
    fit_threshold   INTEGER DEFAULT 45,
    status          TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed')),
    jobs_fetched    INTEGER DEFAULT 0,
    jobs_scored     INTEGER DEFAULT 0,
    jobs_shown      INTEGER DEFAULT 0,
    triggered_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    error           TEXT
);

CREATE TABLE jobs (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source              TEXT NOT NULL,
    source_job_id       TEXT NOT NULL,
    publisher           TEXT,
    title               TEXT NOT NULL,
    company             TEXT,
    description         TEXT,
    apply_url           TEXT,
    employer_logo       TEXT,
    location_raw        TEXT,
    city                TEXT,
    country             TEXT DEFAULT 'ZA',
    is_remote           BOOLEAN DEFAULT FALSE,
    work_mode           TEXT,
    employment_type     TEXT,
    salary_min          NUMERIC,
    salary_max          NUMERIC,
    salary_currency     TEXT DEFAULT 'ZAR',
    salary_period       TEXT,
    salary_raw          TEXT,
    posted_at           TIMESTAMPTZ,
    fetched_at          TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (source, source_job_id, user_id)
);

CREATE TABLE fit_scores (
    id              TEXT PRIMARY KEY DEFAULT gen_random_uuid()::TEXT,
    job_id          TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    user_id         TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    fit_label       TEXT NOT NULL,
    fit_pct         INTEGER NOT NULL,
    why_fit         TEXT[] NOT NULL DEFAULT '{}',
    gaps            TEXT[] NOT NULL DEFAULT '{}',
    recommendation  TEXT,
    scored_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job_id, user_id)
);

CREATE INDEX idx_jobs_user_id ON jobs(user_id);
CREATE INDEX idx_jobs_posted_at ON jobs(posted_at DESC);
CREATE INDEX idx_fit_scores_user_id ON fit_scores(user_id);
CREATE INDEX idx_fit_scores_fit_pct ON fit_scores(fit_pct DESC);
