-- 005_tenders.sql

CREATE TABLE tenders (
    id                  TEXT PRIMARY KEY,
    user_id             TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title               TEXT NOT NULL,
    issuing_body        TEXT NOT NULL,
    reference_number    TEXT,
    value_estimate      TEXT,
    deadline            DATE,
    apply_url           TEXT,
    source              TEXT,
    fit_label           TEXT,
    fit_pct             INTEGER,
    why_fit             TEXT[] NOT NULL DEFAULT '{}',
    disqualifiers       TEXT[] NOT NULL DEFAULT '{}',
    recommendation      TEXT CHECK (recommendation IN ('bid', 'bid_with_partner', 'do_not_bid')),
    response_draft      TEXT,
    scored_at           TIMESTAMPTZ,
    deleted_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_tenders_user_id ON tenders(user_id);
CREATE INDEX idx_tenders_deadline ON tenders(deadline);
