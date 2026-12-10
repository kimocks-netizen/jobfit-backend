-- 007_job_source_pref.sql
ALTER TABLE user_profiles
ADD COLUMN IF NOT EXISTS job_source_preference TEXT NOT NULL DEFAULT 'jsearch'
  CHECK (job_source_preference IN ('auto', 'jsearch', 'adzuna', 'careerjet'));
