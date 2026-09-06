-- NeuroScan AI — User Profile Schema
-- Run this in your Supabase SQL editor

-- ── User profiles table ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS public.user_profiles (
  id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  age             INTEGER CHECK (age >= 1 AND age <= 120),
  gender          TEXT CHECK (gender IN ('male', 'female', 'other', 'prefer_not_to_say')),
  height_cm       NUMERIC(5,1) CHECK (height_cm >= 100 AND height_cm <= 250),
  dominant_hand   TEXT CHECK (dominant_hand IN ('left', 'right', 'ambidextrous')),
  family_history  BOOLEAN DEFAULT FALSE,
  on_pd_medication BOOLEAN DEFAULT FALSE,
  profile_complete BOOLEAN DEFAULT FALSE,
  created_at      TIMESTAMPTZ DEFAULT NOW(),
  updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row Level Security
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;

-- Users can only read/write their own profile
CREATE POLICY "Users can view own profile"
  ON public.user_profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can insert own profile"
  ON public.user_profiles FOR INSERT
  WITH CHECK (auth.uid() = id);

CREATE POLICY "Users can update own profile"
  ON public.user_profiles FOR UPDATE
  USING (auth.uid() = id);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_user_profiles_updated_at
  BEFORE UPDATE ON public.user_profiles
  FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ── Extend test_results with gait/tapping columns (if table exists) ────────
-- Add new test types support (gait_metrics, tapping_metrics)
DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name='test_results' AND column_name='gait_metrics'
  ) THEN
    ALTER TABLE public.test_results ADD COLUMN gait_metrics JSONB;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name='test_results' AND column_name='tapping_metrics'
  ) THEN
    ALTER TABLE public.test_results ADD COLUMN tapping_metrics JSONB;
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_name='test_results' AND column_name='demographics_used'
  ) THEN
    ALTER TABLE public.test_results ADD COLUMN demographics_used JSONB;
  END IF;
END $$;
