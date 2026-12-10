-- 008_starred_jobs.sql

ALTER TABLE jobs ADD COLUMN IF NOT EXISTS starred BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_jobs_starred ON jobs(user_id, starred) WHERE starred = TRUE;

-- Update the TTL cron to exclude starred jobs
SELECT cron.unschedule('delete-expired-jobs');

SELECT cron.schedule(
  'delete-expired-jobs',
  '0 2 * * *',
  $$
    DELETE FROM jobs
    WHERE fetched_at < NOW() - INTERVAL '7 days'
      AND starred = FALSE;
  $$
);
