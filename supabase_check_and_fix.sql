-- ============================================================================
-- NEUROSCAN AI - CHECK AND FIX EXISTING TABLES
-- ============================================================================
-- This script checks what exists and adds missing columns safely
-- ============================================================================

-- ============================================================================
-- 1. CHECK CURRENT test_results TABLE STRUCTURE
-- ============================================================================

-- See what columns currently exist
SELECT 
  'Current test_results columns:' as info,
  column_name,
  data_type,
  is_nullable
FROM information_schema.columns 
WHERE table_name = 'test_results' 
  AND table_schema = 'public'
ORDER BY ordinal_position;

-- ============================================================================
-- 2. ADD ALL MISSING COLUMNS TO test_results
-- ============================================================================

-- Add columns one by one (safe if they already exist)
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS test_type TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS risk_score FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS confidence_band TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS prediction_label TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS raw_probability FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS calibrated_probability FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS model_used TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS fallback_used BOOLEAN DEFAULT false;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS result_data JSONB DEFAULT '{}'::jsonb;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS audio_features JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS drawing_metrics JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS tablet_metrics JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS file_url TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS file_size_bytes INTEGER;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS test_duration_seconds FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW());
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW());

-- Add constraints after columns exist
ALTER TABLE test_results DROP CONSTRAINT IF EXISTS test_results_test_type_check;
ALTER TABLE test_results ADD CONSTRAINT test_results_test_type_check 
  CHECK (test_type IN ('voice', 'spiral', 'wave', 'tablet'));

ALTER TABLE test_results DROP CONSTRAINT IF EXISTS test_results_risk_score_check;
ALTER TABLE test_results ADD CONSTRAINT test_results_risk_score_check 
  CHECK (risk_score >= 0 AND risk_score <= 1);

ALTER TABLE test_results DROP CONSTRAINT IF EXISTS test_results_confidence_band_check;
ALTER TABLE test_results ADD CONSTRAINT test_results_confidence_band_check 
  CHECK (confidence_band IN ('low', 'borderline', 'high'));

ALTER TABLE test_results DROP CONSTRAINT IF EXISTS test_results_prediction_label_check;
ALTER TABLE test_results ADD CONSTRAINT test_results_prediction_label_check 
  CHECK (prediction_label IN ('healthy', 'parkinson'));

-- ============================================================================
-- 3. ENSURE USER_ID COLUMN EXISTS AND HAS FOREIGN KEY
-- ============================================================================

-- Add user_id if it doesn't exist
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS user_id UUID;

-- Add foreign key constraint (drop first if exists)
ALTER TABLE test_results DROP CONSTRAINT IF EXISTS test_results_user_id_fkey;
ALTER TABLE test_results ADD CONSTRAINT test_results_user_id_fkey 
  FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;

-- ============================================================================
-- 4. ENABLE RLS AND CREATE POLICIES
-- ============================================================================

-- Enable RLS
ALTER TABLE test_results ENABLE ROW LEVEL SECURITY;

-- Drop existing policies
DROP POLICY IF EXISTS "Users can view their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can insert their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can update their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can delete their own test results" ON test_results;

-- Create new policies
CREATE POLICY "Users can view their own test results"
  ON test_results FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own test results"
  ON test_results FOR INSERT
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own test results"
  ON test_results FOR UPDATE
  USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own test results"
  ON test_results FOR DELETE
  USING (auth.uid() = user_id);

-- ============================================================================
-- 5. CREATE PROFILES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS profiles (
  id UUID REFERENCES auth.users ON DELETE CASCADE PRIMARY KEY,
  email TEXT NOT NULL,
  full_name TEXT,
  avatar_url TEXT,
  phone TEXT,
  date_of_birth DATE,
  gender TEXT CHECK (gender IN ('male', 'female', 'other', 'prefer_not_to_say')),
  country TEXT,
  medical_history JSONB DEFAULT '{}'::jsonb,
  preferences JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS on profiles
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Profiles policies
DROP POLICY IF EXISTS "Users can view their own profile" ON profiles;
DROP POLICY IF EXISTS "Users can update their own profile" ON profiles;
DROP POLICY IF EXISTS "Users can insert their own profile" ON profiles;

CREATE POLICY "Users can view their own profile"
  ON profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
  ON profiles FOR UPDATE
  USING (auth.uid() = id);

CREATE POLICY "Users can insert their own profile"
  ON profiles FOR INSERT
  WITH CHECK (auth.uid() = id);

-- ============================================================================
-- 6. CREATE DIAGNOSTIC REPORTS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS diagnostic_reports (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  
  report_title TEXT NOT NULL DEFAULT 'Diagnostic Report',
  report_status TEXT DEFAULT 'draft' CHECK (report_status IN ('draft', 'completed', 'archived')),
  
  voice_test_id UUID REFERENCES test_results(id),
  spiral_test_id UUID REFERENCES test_results(id),
  wave_test_id UUID REFERENCES test_results(id),
  tablet_test_id UUID REFERENCES test_results(id),
  
  overall_risk_score FLOAT CHECK (overall_risk_score >= 0 AND overall_risk_score <= 1),
  overall_confidence_band TEXT CHECK (overall_confidence_band IN ('low', 'borderline', 'high')),
  recommendation TEXT,
  
  report_data JSONB DEFAULT '{}'::jsonb,
  
  clinical_notes TEXT,
  reviewed_by TEXT,
  reviewed_at TIMESTAMP WITH TIME ZONE,
  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS on diagnostic_reports
ALTER TABLE diagnostic_reports ENABLE ROW LEVEL SECURITY;

-- Diagnostic reports policies
DROP POLICY IF EXISTS "Users can view their own reports" ON diagnostic_reports;
DROP POLICY IF EXISTS "Users can create their own reports" ON diagnostic_reports;
DROP POLICY IF EXISTS "Users can update their own reports" ON diagnostic_reports;
DROP POLICY IF EXISTS "Users can delete their own reports" ON diagnostic_reports;

CREATE POLICY "Users can view their own reports"
  ON diagnostic_reports FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can create their own reports"
  ON diagnostic_reports FOR INSERT
  WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own reports"
  ON diagnostic_reports FOR UPDATE
  USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own reports"
  ON diagnostic_reports FOR DELETE
  USING (auth.uid() = user_id);

-- ============================================================================
-- 7. CREATE USER SESSIONS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_sessions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  
  session_start TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  session_end TIMESTAMP WITH TIME ZONE,
  duration_seconds INTEGER,
  
  device_type TEXT,
  browser TEXT,
  os TEXT,
  ip_address INET,
  
  pages_visited INTEGER DEFAULT 0,
  tests_completed INTEGER DEFAULT 0,
  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS on user_sessions
ALTER TABLE user_sessions ENABLE ROW LEVEL SECURITY;

-- User sessions policies
DROP POLICY IF EXISTS "Users can view their own sessions" ON user_sessions;
DROP POLICY IF EXISTS "Users can insert their own sessions" ON user_sessions;

CREATE POLICY "Users can view their own sessions"
  ON user_sessions FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own sessions"
  ON user_sessions FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- ============================================================================
-- 8. CREATE FUNCTIONS AND TRIGGERS
-- ============================================================================

-- Function to handle new user creation
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.profiles (id, email, full_name)
  VALUES (
    NEW.id, 
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', 'User')
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create trigger for new user signup
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION public.handle_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = TIMEZONE('utc', NOW());
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create updated_at triggers
DROP TRIGGER IF EXISTS set_updated_at_profiles ON profiles;
DROP TRIGGER IF EXISTS set_updated_at_test_results ON test_results;
DROP TRIGGER IF EXISTS set_updated_at_diagnostic_reports ON diagnostic_reports;

CREATE TRIGGER set_updated_at_profiles
  BEFORE UPDATE ON profiles
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

CREATE TRIGGER set_updated_at_test_results
  BEFORE UPDATE ON test_results
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

CREATE TRIGGER set_updated_at_diagnostic_reports
  BEFORE UPDATE ON diagnostic_reports
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

-- ============================================================================
-- 9. CREATE INDEXES
-- ============================================================================

-- Test results indexes
CREATE INDEX IF NOT EXISTS test_results_user_id_idx ON test_results(user_id);
CREATE INDEX IF NOT EXISTS test_results_test_type_idx ON test_results(test_type);
CREATE INDEX IF NOT EXISTS test_results_created_at_idx ON test_results(created_at DESC);
CREATE INDEX IF NOT EXISTS test_results_user_type_idx ON test_results(user_id, test_type);

-- Profiles indexes
CREATE INDEX IF NOT EXISTS profiles_email_idx ON profiles(email);

-- Diagnostic reports indexes
CREATE INDEX IF NOT EXISTS diagnostic_reports_user_id_idx ON diagnostic_reports(user_id);
CREATE INDEX IF NOT EXISTS diagnostic_reports_created_at_idx ON diagnostic_reports(created_at DESC);
CREATE INDEX IF NOT EXISTS diagnostic_reports_status_idx ON diagnostic_reports(report_status);

-- User sessions indexes
CREATE INDEX IF NOT EXISTS user_sessions_user_id_idx ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS user_sessions_created_at_idx ON user_sessions(created_at DESC);

-- ============================================================================
-- 10. CREATE HELPFUL VIEW
-- ============================================================================

-- Drop and recreate view
DROP VIEW IF EXISTS user_test_summary;

CREATE VIEW user_test_summary AS
SELECT 
  u.id as user_id,
  u.email,
  COALESCE(p.full_name, 'Unknown') as full_name,
  COUNT(DISTINCT tr.id) as total_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'voice' THEN tr.id END) as voice_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'spiral' THEN tr.id END) as spiral_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'wave' THEN tr.id END) as wave_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'tablet' THEN tr.id END) as tablet_tests,
  ROUND(AVG(tr.risk_score)::numeric, 3) as avg_risk_score,
  MAX(tr.created_at) as last_test_date
FROM auth.users u
LEFT JOIN profiles p ON p.id = u.id
LEFT JOIN test_results tr ON tr.user_id = u.id
GROUP BY u.id, u.email, p.full_name;

-- Grant permissions
GRANT SELECT ON user_test_summary TO authenticated;

-- ============================================================================
-- 11. VERIFICATION AND SUCCESS MESSAGE
-- ============================================================================

-- Show final structure of test_results table
SELECT 'FINAL test_results STRUCTURE:' as info;
SELECT 
  column_name,
  data_type,
  is_nullable,
  column_default
FROM information_schema.columns 
WHERE table_name = 'test_results' 
  AND table_schema = 'public'
ORDER BY ordinal_position;

-- Show all tables with RLS status
SELECT 'ALL TABLES WITH RLS STATUS:' as info;
SELECT 
  tablename as table_name,
  CASE WHEN rowsecurity THEN '✅ Enabled' ELSE '❌ Disabled' END as rls_status
FROM pg_tables 
WHERE tablename IN ('profiles', 'test_results', 'diagnostic_reports', 'user_sessions')
  AND schemaname = 'public'
ORDER BY tablename;

-- Show success
SELECT '🎉 SETUP COMPLETE! Your database is ready!' as status;
SELECT '✅ test_results table enhanced with all required columns' as step_1;
SELECT '✅ profiles, diagnostic_reports, user_sessions tables created' as step_2;
SELECT '✅ RLS policies applied for security' as step_3;
SELECT '✅ Indexes created for performance' as step_4;
SELECT '✅ Triggers setup for auto-timestamps' as step_5;

-- ============================================================================
-- READY TO USE! 🚀
-- ============================================================================