-- ============================================================================
-- NEUROSCAN AI - FINAL SETUP (No Transaction Issues)
-- ============================================================================
-- This version removes CONCURRENTLY to avoid transaction errors
-- ============================================================================

-- ============================================================================
-- 1. USER PROFILES TABLE (Safe creation)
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

-- Enable RLS
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Drop and recreate policies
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

-- Create index (simple version)
CREATE INDEX IF NOT EXISTS profiles_email_idx ON profiles(email);

-- ============================================================================
-- 2. MODIFY EXISTING TEST_RESULTS TABLE
-- ============================================================================

-- Add missing columns to existing test_results table
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS raw_probability FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS calibrated_probability FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS model_used TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS fallback_used BOOLEAN DEFAULT false;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS audio_features JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS drawing_metrics JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS tablet_metrics JSONB;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS file_url TEXT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS file_size_bytes INTEGER;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS test_duration_seconds FLOAT;
ALTER TABLE test_results ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW());

-- Enable RLS
ALTER TABLE test_results ENABLE ROW LEVEL SECURITY;

-- Drop and recreate policies
DROP POLICY IF EXISTS "Users can view their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can insert their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can update their own test results" ON test_results;
DROP POLICY IF EXISTS "Users can delete their own test results" ON test_results;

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
-- 3. DIAGNOSTIC REPORTS TABLE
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

-- Enable RLS
ALTER TABLE diagnostic_reports ENABLE ROW LEVEL SECURITY;

-- Policies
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
-- 4. USER SESSIONS TABLE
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

-- Enable RLS
ALTER TABLE user_sessions ENABLE ROW LEVEL SECURITY;

-- Policies
DROP POLICY IF EXISTS "Users can view their own sessions" ON user_sessions;
DROP POLICY IF EXISTS "Users can insert their own sessions" ON user_sessions;

CREATE POLICY "Users can view their own sessions"
  ON user_sessions FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own sessions"
  ON user_sessions FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- ============================================================================
-- 5. FUNCTIONS & TRIGGERS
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

-- Drop and recreate trigger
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

-- Drop and recreate updated_at triggers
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
-- 6. CREATE INDEXES (Simple version, no CONCURRENTLY)
-- ============================================================================

-- Test results indexes
CREATE INDEX IF NOT EXISTS test_results_user_id_idx ON test_results(user_id);
CREATE INDEX IF NOT EXISTS test_results_test_type_idx ON test_results(test_type);
CREATE INDEX IF NOT EXISTS test_results_created_at_idx ON test_results(created_at DESC);
CREATE INDEX IF NOT EXISTS test_results_user_type_idx ON test_results(user_id, test_type);

-- Diagnostic reports indexes
CREATE INDEX IF NOT EXISTS diagnostic_reports_user_id_idx ON diagnostic_reports(user_id);
CREATE INDEX IF NOT EXISTS diagnostic_reports_created_at_idx ON diagnostic_reports(created_at DESC);
CREATE INDEX IF NOT EXISTS diagnostic_reports_status_idx ON diagnostic_reports(report_status);

-- User sessions indexes
CREATE INDEX IF NOT EXISTS user_sessions_user_id_idx ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS user_sessions_created_at_idx ON user_sessions(created_at DESC);

-- ============================================================================
-- 7. CREATE USEFUL VIEW
-- ============================================================================

-- Drop and recreate view
DROP VIEW IF EXISTS user_test_summary;

CREATE VIEW user_test_summary AS
SELECT 
  u.id as user_id,
  u.email,
  p.full_name,
  COUNT(DISTINCT tr.id) as total_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'voice' THEN tr.id END) as voice_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'spiral' THEN tr.id END) as spiral_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'wave' THEN tr.id END) as wave_tests,
  COUNT(DISTINCT CASE WHEN tr.test_type = 'tablet' THEN tr.id END) as tablet_tests,
  AVG(tr.risk_score) as avg_risk_score,
  MAX(tr.created_at) as last_test_date
FROM auth.users u
LEFT JOIN profiles p ON p.id = u.id
LEFT JOIN test_results tr ON tr.user_id = u.id
GROUP BY u.id, u.email, p.full_name;

-- Grant permissions
GRANT SELECT ON user_test_summary TO authenticated;

-- ============================================================================
-- 8. SUCCESS MESSAGE
-- ============================================================================

-- Show success and table info
SELECT 'Setup Complete! ✅' as status;

SELECT 
  'Table: ' || tablename as table_info,
  'RLS: ' || CASE WHEN rowsecurity THEN 'Enabled ✅' ELSE 'Disabled ❌' END as security
FROM pg_tables 
WHERE tablename IN ('profiles', 'test_results', 'diagnostic_reports', 'user_sessions')
  AND schemaname = 'public'
ORDER BY tablename;

-- Show your users
SELECT 'Your Users:' as info;
SELECT id, email, created_at FROM auth.users ORDER BY created_at DESC LIMIT 5;

-- ============================================================================
-- READY TO USE! 🎉
-- ============================================================================