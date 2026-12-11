-- 006_jobs_ttl.sql
-- Auto-delete jobs older than 7 days via pg_cron
-- Excludes jobs where user has a matching application (title + company)
-- Run this in Supabase SQL editor

CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Drop old schedule if it exists, then recreate with the applied-jobs exclusion
SELECT cron.unschedule('delete-expired-jobs');

SELECT cron.schedule(
  'delete-expired-jobs',
  '0 2 * * *',
  $$
    DELETE FROM jobs j
    WHERE j.fetched_at < NOW() - INTERVAL '7 days'
      AND NOT EXISTS (
        SELECT 1 FROM applications a
        WHERE a.user_id = j.user_id
          AND LOWER(TRIM(a.job_title)) = LOWER(TRIM(j.title))
          AND LOWER(TRIM(a.company))   = LOWER(TRIM(j.company))
      );
  $$
);
