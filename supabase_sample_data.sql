-- ============================================================================
-- NEUROSCAN AI - SAMPLE DATA INSERTION
-- ============================================================================
-- Run this AFTER creating a user account through your app
-- Replace 'your-user-id-here' with your actual user ID
-- ============================================================================

-- ============================================================================
-- HOW TO GET YOUR USER ID:
-- ============================================================================
-- 1. Sign up at http://localhost:5174/signup
-- 2. Check auth.users table in Supabase to get your ID
-- 3. Replace 'your-user-id-here' below with actual UUID
-- 
-- Or run this to see all users:
-- SELECT id, email FROM auth.users ORDER BY created_at DESC;
-- ============================================================================

-- ============================================================================
-- SAMPLE TEST RESULTS
-- ============================================================================

-- Sample Voice Test Results
INSERT INTO test_results (
  user_id,
  test_type,
  risk_score,
  confidence_band,
  prediction_label,
  raw_probability,
  calibrated_probability,
  model_used,
  fallback_used,
  result_data,
  audio_features,
  test_duration_seconds
) VALUES 
(
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS WITH REAL USER ID
  'voice',
  0.72,
  'high',
  'parkinson',
  0.68,
  0.72,
  'xgboost',
  false,
  '{
    "accuracy": 0.92,
    "model_version": "v2.1",
    "preprocessing": "mfcc_normalized"
  }'::jsonb,
  '{
    "jitter": 0.0051,
    "shimmer": 0.0312,
    "hnr": 18.23,
    "mfcc": [12.5, -2.1, 4.3, -1.8],
    "spectral_centroid": 1245.6
  }'::jsonb,
  45.2
),

-- Sample Spiral Drawing Test
(
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS WITH REAL USER ID
  'spiral',
  0.45,
  'borderline',
  'healthy',
  0.42,
  0.45,
  'efficientnet',
  false,
  '{
    "accuracy": 0.89,
    "model_version": "frozen_backbone_v1.0",
    "preprocessing": "adaptive_normalization"
  }'::jsonb,
  '{
    "dark_pct": 15.3,
    "tremor_frequency": 4.2,
    "stroke_width_variance": 0.23
  }'::jsonb,
  12.8
),

-- Sample Wave Drawing Test
(
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS WITH REAL USER ID
  'wave',
  0.28,
  'low',
  'healthy',
  0.25,
  0.28,
  'efficientnet',
  false,
  '{
    "accuracy": 0.91,
    "model_version": "frozen_backbone_v1.0",
    "preprocessing": "adaptive_normalization"
  }'::jsonb,
  '{
    "dark_pct": 12.7,
    "line_smoothness": 0.85,
    "amplitude_consistency": 0.92
  }'::jsonb,
  8.5
),

-- Sample Tablet Test (Kinematic)
(
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS WITH REAL USER ID
  'tablet',
  0.63,
  'borderline',
  'parkinson',
  0.61,
  0.63,
  'random_forest',
  false,
  '{
    "accuracy": 0.87,
    "model_version": "kinematic_v1.5",
    "features_used": 47
  }'::jsonb,
  '{
    "pressure_variance": 0.34,
    "velocity_jerk": 2.15,
    "pen_up_time": 0.12,
    "stroke_length": 125.6,
    "tremor_amplitude": 0.08
  }'::jsonb,
  35.7
),

-- Another Voice Test (Different Result)
(
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS WITH REAL USER ID
  'voice',
  0.15,
  'low',
  'healthy',
  0.12,
  0.15,
  'xgboost',
  false,
  '{
    "accuracy": 0.93,
    "model_version": "v2.1",
    "preprocessing": "mfcc_normalized"
  }'::jsonb,
  '{
    "jitter": 0.0023,
    "shimmer": 0.0156,
    "hnr": 22.45,
    "mfcc": [11.2, -1.5, 3.8, -0.9],
    "spectral_centroid": 1189.3
  }'::jsonb,
  42.1
);

-- ============================================================================
-- SAMPLE DIAGNOSTIC REPORT
-- ============================================================================

-- Get the test IDs we just inserted (replace user ID)
WITH user_tests AS (
  SELECT 
    id,
    test_type,
    risk_score
  FROM test_results 
  WHERE user_id = 'your-user-id-here'::uuid  -- 🚨 REPLACE THIS
  ORDER BY created_at DESC
  LIMIT 4
)
INSERT INTO diagnostic_reports (
  user_id,
  report_title,
  report_status,
  voice_test_id,
  spiral_test_id,
  wave_test_id,
  tablet_test_id,
  overall_risk_score,
  overall_confidence_band,
  recommendation,
  report_data
)
SELECT 
  'your-user-id-here'::uuid,  -- 🚨 REPLACE THIS
  'Multi-Modal Assessment - ' || to_char(now(), 'Mon YYYY'),
  'completed',
  (SELECT id FROM user_tests WHERE test_type = 'voice' LIMIT 1),
  (SELECT id FROM user_tests WHERE test_type = 'spiral' LIMIT 1),
  (SELECT id FROM user_tests WHERE test_type = 'wave' LIMIT 1),
  (SELECT id FROM user_tests WHERE test_type = 'tablet' LIMIT 1),
  0.46,  -- Average of risk scores
  'borderline',
  'Based on multi-modal analysis, results show borderline indicators. Recommend follow-up assessment with healthcare provider and repeat testing in 6 months.',
  '{
    "assessment_date": "2024-01-15",
    "modalities_tested": ["voice", "spiral", "wave", "tablet"],
    "key_findings": {
      "voice": "Slight vocal tremor detected",
      "motor": "Minor hand tremor in drawing tasks",
      "overall": "Subtle signs warrant monitoring"
    },
    "recommendations": [
      "Clinical follow-up recommended",
      "Lifestyle modifications",
      "Regular monitoring",
      "Exercise program"
    ]
  }'::jsonb;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Check inserted data (replace user ID)
SELECT 
  'Test Results' as table_name,
  test_type,
  risk_score,
  confidence_band,
  created_at
FROM test_results 
WHERE user_id = 'your-user-id-here'::uuid  -- 🚨 REPLACE THIS
ORDER BY created_at DESC;

-- Check diagnostic report
SELECT 
  'Diagnostic Reports' as table_name,
  report_title,
  overall_risk_score,
  overall_confidence_band,
  created_at
FROM diagnostic_reports 
WHERE user_id = 'your-user-id-here'::uuid  -- 🚨 REPLACE THIS
ORDER BY created_at DESC;

-- ============================================================================
-- EASY USER ID FINDER
-- ============================================================================

-- Run this first to find your user ID:
SELECT 
  'User Information' as info,
  id as user_id,
  email,
  created_at,
  '👆 Copy this UUID and replace "your-user-id-here" above' as instructions
FROM auth.users 
ORDER BY created_at DESC 
LIMIT 5;

-- ============================================================================
-- INSTRUCTIONS:
-- ============================================================================
-- 
-- 1. First, create a user account at: http://localhost:5174/signup
-- 
-- 2. Run this query to get your user ID:
--    SELECT id, email FROM auth.users ORDER BY created_at DESC;
-- 
-- 3. Replace ALL instances of 'your-user-id-here' in this file with your real UUID
-- 
-- 4. Run the INSERT statements above
-- 
-- 5. Verify data was inserted with the SELECT queries at the end
-- 
-- ============================================================================