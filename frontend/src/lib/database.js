import { supabase } from './supabase'

/**
 * Database helper functions for NeuroScan AI
 * Handles all database operations with Supabase
 */

// ============================================================================
// USER PROFILE OPERATIONS (user_profiles table)
// ============================================================================

/**
 * Get user demographic profile
 */
export const getUserProfile = async () => {
  const { data: { user } } = await supabase.auth.getUser()
  if (!user) return { data: null, error: { message: 'Not authenticated' } }

  const { data, error } = await supabase
    .from('user_profiles')
    .select('*')
    .eq('id', user.id)
    .maybeSingle()

  return { data, error }
}

/**
 * Save / upsert user demographic profile
 */
export const saveUserProfile = async (profile) => {
  const { data: { user } } = await supabase.auth.getUser()
  if (!user) return { data: null, error: { message: 'Not authenticated' } }

  const { data, error } = await supabase
    .from('user_profiles')
    .upsert({
      id: user.id,
      age:              profile.age             ?? null,
      gender:           profile.gender          ?? null,
      height_cm:        profile.height_cm       ?? null,
      dominant_hand:    profile.dominant_hand   ?? null,
      family_history:   profile.family_history  ?? false,
      on_pd_medication: profile.on_pd_medication ?? false,
      profile_complete: true,
    }, { onConflict: 'id' })
    .select()
    .single()

  return { data, error }
}

/**
 * Get profile as demographics dict for backend requests
 */
export const getProfileAsDemographics = async () => {
  const { data } = await getUserProfile()
  if (!data) return null
  return {
    age:           data.age,
    gender:        data.gender,
    height_cm:     data.height_cm,
    dominant_hand: data.dominant_hand,
    family_history:  data.family_history,
    on_medication:   data.on_pd_medication,
  }
}

// ── Legacy profile helpers (keep for backward compat) ─────────────────────
export const getProfile = async (userId) => {
  const { data, error } = await supabase
    .from('profiles')
    .select('*')
    .eq('id', userId)
    .maybeSingle()
  return { data, error }
}

export const updateProfile = async (userId, updates) => {
  const { data, error } = await supabase
    .from('profiles')
    .upsert({ id: userId, ...updates })
    .select()
    .single()
  return { data, error }
}

// ============================================================================
// TEST RESULTS OPERATIONS
// ============================================================================

/**
 * Save test result to database
 * @param {Object} testData - Test result data
 * @returns {Object} { data, error }
 */
export const saveTestResult = async (testData) => {
  const { data: { user } } = await supabase.auth.getUser()
  
  if (!user) {
    return { data: null, error: { message: 'User not authenticated' } }
  }

  const { data, error } = await supabase
    .from('test_results')
    .insert({
      user_id: user.id,
      test_type: testData.test_type || testData.draw_type, // 'voice', 'spiral', 'wave', 'tablet'
      risk_score: testData.risk,
      confidence_band: testData.band, // 'low', 'borderline', 'high'
      prediction_label: testData.label, // 'healthy', 'parkinson'
      raw_probability: testData.raw_prob,
      calibrated_probability: testData.risk,
      model_used: testData.fallback ? 'hog' : 'efficientnet',
      fallback_used: testData.fallback || false,
      result_data: testData,
      audio_features: testData.features || null,
      drawing_metrics: testData.dark_pct ? { dark_pct: testData.dark_pct } : null,
      file_size_bytes: testData.file_size || null,
      test_duration_seconds: testData.duration || null
    })
    .select()
    .single()

  return { data, error }
}

/**
 * Get all test results for current user
 */
export const getUserTestResults = async (filters = {}) => {
  const { data: { user } } = await supabase.auth.getUser()
  
  if (!user) {
    return { data: null, error: { message: 'User not authenticated' } }
  }

  let query = supabase
    .from('test_results')
    .select('*')
    .eq('user_id', user.id)
    .order('created_at', { ascending: false })

  // Apply filters
  if (filters.test_type) {
    query = query.eq('test_type', filters.test_type)
  }
  if (filters.limit) {
    query = query.limit(filters.limit)
  }

  const { data, error } = await query
  return { data, error }
}

/**
 * Get single test result by ID
 */
export const getTestResult = async (testId) => {
  const { data, error } = await supabase
    .from('test_results')
    .select('*')
    .eq('id', testId)
    .single()
  
  return { data, error }
}

/**
 * Delete test result
 */
export const deleteTestResult = async (testId) => {
  const { error } = await supabase
    .from('test_results')
    .delete()
    .eq('id', testId)
  
  return { error }
}

/**
 * Get user statistics
 */
export const getUserStats = async () => {
  const { data: { user } } = await supabase.auth.getUser()
  
  if (!user) {
    return { data: null, error: { message: 'User not authenticated' } }
  }

  const { data, error } = await supabase
    .from('test_results')
    .select('test_type, risk_score, confidence_band, created_at')
    .eq('user_id', user.id)

  if (error) return { data: null, error }

  // Calculate statistics
  const stats = {
    total_tests: data.length,
    voice_tests: data.filter(t => t.test_type === 'voice').length,
    spiral_tests: data.filter(t => t.test_type === 'spiral').length,
    wave_tests: data.filter(t => t.test_type === 'wave').length,
    tablet_tests: data.filter(t => t.test_type === 'tablet').length,
    avg_risk_score: data.length > 0 
      ? (data.reduce((sum, t) => sum + t.risk_score, 0) / data.length).toFixed(3)
      : 0,
    high_risk_tests: data.filter(t => t.confidence_band === 'high').length,
    last_test_date: data.length > 0 ? data[0].created_at : null
  }

  return { data: stats, error: null }
}

// ============================================================================
// DIAGNOSTIC REPORTS OPERATIONS
// ============================================================================

/**
 * Create diagnostic report
 */
export const createDiagnosticReport = async (reportData) => {
  const { data: { user } } = await supabase.auth.getUser()
  
  if (!user) {
    return { data: null, error: { message: 'User not authenticated' } }
  }

  const { data, error } = await supabase
    .from('diagnostic_reports')
    .insert({
      user_id: user.id,
      report_title: reportData.title || 'Diagnostic Report',
      report_status: 'completed',
      voice_test_id: reportData.voice_test_id || null,
      spiral_test_id: reportData.spiral_test_id || null,
      wave_test_id: reportData.wave_test_id || null,
      tablet_test_id: reportData.tablet_test_id || null,
      overall_risk_score: reportData.overall_risk_score,
      overall_confidence_band: reportData.overall_confidence_band,
      recommendation: reportData.recommendation,
      report_data: reportData
    })
    .select()
    .single()

  return { data, error }
}

/**
 * Get all diagnostic reports for user
 */
export const getUserReports = async () => {
  const { data: { user } } = await supabase.auth.getUser()
  
  if (!user) {
    return { data: null, error: { message: 'User not authenticated' } }
  }

  const { data, error } = await supabase
    .from('diagnostic_reports')
    .select('*')
    .eq('user_id', user.id)
    .order('created_at', { ascending: false })

  return { data, error }
}

/**
 * Get single report by ID with all test results
 */
export const getReportWithTests = async (reportId) => {
  const { data: report, error: reportError } = await supabase
    .from('diagnostic_reports')
    .select('*')
    .eq('id', reportId)
    .single()

  if (reportError) return { data: null, error: reportError }

  // Fetch related test results
  const testIds = [
    report.voice_test_id,
    report.spiral_test_id,
    report.wave_test_id,
    report.tablet_test_id
  ].filter(Boolean)

  if (testIds.length > 0) {
    const { data: tests, error: testsError } = await supabase
      .from('test_results')
      .select('*')
      .in('id', testIds)

    if (testsError) return { data: report, error: testsError }

    report.tests = tests
  }

  return { data: report, error: null }
}

// ============================================================================
// REALTIME SUBSCRIPTIONS (Optional)
// ============================================================================

/**
 * Subscribe to test results changes
 */
export const subscribeToTestResults = (userId, callback) => {
  const channel = supabase
    .channel('test_results_changes')
    .on(
      'postgres_changes',
      {
        event: '*',
        schema: 'public',
        table: 'test_results',
        filter: `user_id=eq.${userId}`
      },
      callback
    )
    .subscribe()

  return channel
}

/**
 * Unsubscribe from realtime channel
 */
export const unsubscribe = (channel) => {
  supabase.removeChannel(channel)
}

// ============================================================================
// EXPORT ALL
// ============================================================================

export default {
  // Profile
  getProfile,
  updateProfile,
  
  // Test Results
  saveTestResult,
  getUserTestResults,
  getTestResult,
  deleteTestResult,
  getUserStats,
  
  // Reports
  createDiagnosticReport,
  getUserReports,
  getReportWithTests,
  
  // Realtime
  subscribeToTestResults,
  unsubscribe
}
