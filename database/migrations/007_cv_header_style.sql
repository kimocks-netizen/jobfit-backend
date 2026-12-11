-- 007_cv_header_style.sql
-- Add CV header style preference to user_profiles
-- Run in Supabase SQL editor

ALTER TABLE user_profiles
  ADD COLUMN IF NOT EXISTS cv_header_style TEXT NOT NULL DEFAULT 'blue'
  CHECK (cv_header_style IN ('blue', 'image'));
