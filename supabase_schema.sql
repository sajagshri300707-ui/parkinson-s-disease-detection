-- ============================================================================
-- NEUROSCAN AI - SUPABASE DATABASE SCHEMA
-- ============================================================================
-- Run this SQL in Supabase SQL Editor: 
-- https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/editor
-- ============================================================================

-- ============================================================================
-- 1. USER PROFILES TABLE
-- ============================================================================
-- Stores extended user information beyond auth.users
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

-- Enable Row Level Security
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Create policies for profiles
CREATE POLICY "Users can view their own profile"
  ON profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
  ON profiles FOR UPDATE
  USING (auth.uid() = id);

CREATE POLICY "Users can insert their own profile"
  ON profiles FOR INSERT
  WITH CHECK (auth.uid() = id);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS profiles_email_idx ON profiles(email);

-- ============================================================================
-- 2. TEST RESULTS TABLE
-- ============================================================================
-- Stores all test results (voice, drawing, tablet)
CREATE TABLE IF NOT EXISTS test_results (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  test_type TEXT NOT NULL CHECK (test_type IN ('voice', 'spiral', 'wave', 'tablet')),
  
  -- Risk assessment
  risk_score FLOAT NOT NULL CHECK (risk_score >= 0 AND risk_score <= 1),
  confidence_band TEXT CHECK (confidence_band IN ('low', 'borderline', 'high')),
  prediction_label TEXT CHECK (prediction_label IN ('healthy', 'parkinson')),
  
  -- Test metadata
  raw_probability FLOAT,
  calibrated_probability FLOAT,
  model_used TEXT, -- 'efficientnet', 'hog', 'xgboost', etc.
  fallback_used BOOLEAN DEFAULT false,
  
  -- Test-specific data stored as JSON
  result_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  
  -- Audio features (for voice tests)
  audio_features JSONB,
  
  -- Drawing metrics (for spiral/wave tests)
  drawing_metrics JSONB,
  
  -- Tablet kinematic data
  tablet_metrics JSONB,
  
  -- File references
  file_url TEXT,
  file_size_bytes INTEGER,
  
  -- Timestamps
  test_duration_seconds FLOAT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS
ALTER TABLE test_results ENABLE ROW LEVEL SECURITY;

-- Create policies for test_results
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

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS test_results_user_id_idx ON test_results(user_id);
CREATE INDEX IF NOT EXISTS test_results_test_type_idx ON test_results(test_type);
CREATE INDEX IF NOT EXISTS test_results_created_at_idx ON test_results(created_at DESC);
CREATE INDEX IF NOT EXISTS test_results_user_type_idx ON test_results(user_id, test_type);

-- ============================================================================
-- 3. DIAGNOSTIC REPORTS TABLE
-- ============================================================================
-- Stores comprehensive multi-modal reports
CREATE TABLE IF NOT EXISTS diagnostic_reports (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  
  -- Report metadata
  report_title TEXT NOT NULL DEFAULT 'Diagnostic Report',
  report_status TEXT DEFAULT 'draft' CHECK (report_status IN ('draft', 'completed', 'archived')),
  
  -- Test IDs included in this report
  voice_test_id UUID REFERENCES test_results(id),
  spiral_test_id UUID REFERENCES test_results(id),
  wave_test_id UUID REFERENCES test_results(id),
  tablet_test_id UUID REFERENCES test_results(id),
  
  -- Aggregated results
  overall_risk_score FLOAT CHECK (overall_risk_score >= 0 AND overall_risk_score <= 1),
  overall_confidence_band TEXT CHECK (overall_confidence_band IN ('low', 'borderline', 'high')),
  recommendation TEXT,
  
  -- Full report data
  report_data JSONB DEFAULT '{}'::jsonb,
  
  -- Clinical notes (optional, for future use)
  clinical_notes TEXT,
  reviewed_by TEXT,
  reviewed_at TIMESTAMP WITH TIME ZONE,
  
  -- Timestamps
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS
ALTER TABLE diagnostic_reports ENABLE ROW LEVEL SECURITY;

-- Create policies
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

-- Create indexes
CREATE INDEX IF NOT EXISTS diagnostic_reports_user_id_idx ON diagnostic_reports(user_id);
CREATE INDEX IF NOT EXISTS diagnostic_reports_created_at_idx ON diagnostic_reports(created_at DESC);
CREATE INDEX IF NOT EXISTS diagnostic_reports_status_idx ON diagnostic_reports(report_status);

-- ============================================================================
-- 4. USER SESSIONS TABLE (Optional - for analytics)
-- ============================================================================
-- Track user sessions and engagement
CREATE TABLE IF NOT EXISTS user_sessions (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  
  -- Session info
  session_start TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  session_end TIMESTAMP WITH TIME ZONE,
  duration_seconds INTEGER,
  
  -- Device info
  device_type TEXT,
  browser TEXT,
  os TEXT,
  ip_address INET,
  
  -- Activity
  pages_visited INTEGER DEFAULT 0,
  tests_completed INTEGER DEFAULT 0,
  
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS
ALTER TABLE user_sessions ENABLE ROW LEVEL SECURITY;

-- Create policies
CREATE POLICY "Users can view their own sessions"
  ON user_sessions FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own sessions"
  ON user_sessions FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- Create indexes
CREATE INDEX IF NOT EXISTS user_sessions_user_id_idx ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS user_sessions_created_at_idx ON user_sessions(created_at DESC);

-- ============================================================================
-- 5. TRIGGERS & FUNCTIONS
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

-- Trigger: Create profile on user signup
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

-- Triggers for updated_at
DROP TRIGGER IF EXISTS set_updated_at_profiles ON profiles;
CREATE TRIGGER set_updated_at_profiles
  BEFORE UPDATE ON profiles
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

DROP TRIGGER IF EXISTS set_updated_at_test_results ON test_results;
CREATE TRIGGER set_updated_at_test_results
  BEFORE UPDATE ON test_results
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

DROP TRIGGER IF EXISTS set_updated_at_diagnostic_reports ON diagnostic_reports;
CREATE TRIGGER set_updated_at_diagnostic_reports
  BEFORE UPDATE ON diagnostic_reports
  FOR EACH ROW EXECUTE FUNCTION public.handle_updated_at();

-- ============================================================================
-- 6. USEFUL VIEWS (Optional but helpful)
-- ============================================================================

-- View: User test summary
CREATE OR REPLACE VIEW user_test_summary AS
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

-- ============================================================================
-- 7. SAMPLE DATA (Optional - for testing)
-- ============================================================================

-- You can insert sample test results for testing
-- Note: Replace 'your-user-id' with actual user UUID after signup

/*
INSERT INTO test_results (user_id, test_type, risk_score, confidence_band, prediction_label, result_data)
VALUES 
  (
    'your-user-id-here'::uuid,
    'voice',
    0.72,
    'high',
    'parkinson',
    '{"accuracy": 0.92, "features": {"jitter": 0.005, "shimmer": 0.03}}'::jsonb
  ),
  (
    'your-user-id-here'::uuid,
    'spiral',
    0.45,
    'borderline',
    'healthy',
    '{"accuracy": 0.89, "dark_pct": 15.3}'::jsonb
  );
*/

-- ============================================================================
-- 8. GRANTS & PERMISSIONS
-- ============================================================================

-- Grant usage on sequences
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated;

-- Grant select on views
GRANT SELECT ON user_test_summary TO authenticated;

-- ============================================================================
-- SETUP COMPLETE! 🎉
-- ============================================================================
-- 
-- Next steps:
-- 1. Run this SQL in Supabase SQL Editor
-- 2. Verify tables created: Check "Table Editor" in dashboard
-- 3. Test RLS policies: Try inserting/selecting as different users
-- 4. Configure authentication providers (Email, Google, GitHub)
-- 5. Update your frontend to save test results to database
--
-- ============================================================================
