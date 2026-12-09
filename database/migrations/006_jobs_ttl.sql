-- 006_jobs_ttl.sql
-- Auto-delete jobs older than 7 days via pg_cron
-- Run this in Supabase SQL editor

-- Enable pg_cron extension (already available in Supabase)
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Schedule daily cleanup at 2am UTC — delete jobs + cascade fit_scores older than 7 days
SELECT cron.schedule(
  'delete-expired-jobs',
  '0 2 * * *',
  $$
    DELETE FROM jobs
    WHERE fetched_at < NOW() - INTERVAL '7 days';
  $$
);
