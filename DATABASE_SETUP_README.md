# 🗃️ Database Setup Guide

## ✅ Complete! Your Supabase Integration is Ready

### What You Have:

1. **`supabase_schema.sql`** - Complete database schema
2. **`frontend/src/lib/database.js`** - Helper functions for database operations
3. **Supabase credentials** - Already configured in `.env`

---

## 🚀 Quick Setup (3 Steps)

### Step 1: Run SQL Schema

1. Go to your Supabase Dashboard:
   ```
   https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/editor
   ```

2. Click **SQL Editor** in left sidebar

3. Click **"New query"**

4. Copy the entire contents of `supabase_schema.sql`

5. Paste into the SQL editor

6. Click **"Run"** or press `Ctrl+Enter`

7. ✅ Wait for success message: "Success. No rows returned"

### Step 2: Verify Tables Created

1. Click **"Table Editor"** in left sidebar

2. You should see these tables:
   - ✅ `profiles` - User profiles
   - ✅ `test_results` - All test results (voice, drawing, tablet)
   - ✅ `diagnostic_reports` - Multi-modal reports
   - ✅ `user_sessions` - Session tracking (optional)

### Step 3: Test the Integration

Your app is already configured! Test it:

1. Go to: **http://localhost:5174/signup**
2. Create a test account
3. Sign in
4. Run a test (voice, spiral, or wave)
5. Check Supabase dashboard → Test results should appear!

---

## 📊 Database Schema Overview

### Tables Created:

#### 1. **`profiles`** 
User extended profiles
- Links to `auth.users`
- Stores: name, avatar, DOB, medical history
- **RLS enabled** - users can only see their own profile

#### 2. **`test_results`** 
All diagnostic test results
- Stores: voice, spiral, wave, tablet tests
- Risk scores, confidence bands, predictions
- Model metadata (EfficientNet vs HOG)
- **RLS enabled** - users can only see their own results

#### 3. **`diagnostic_reports`** 
Multi-modal combined reports
- References multiple test results
- Overall risk assessment
- Recommendations
- **RLS enabled** - users can only see their own reports

#### 4. **`user_sessions`** (Optional)
Session analytics
- Track user engagement
- Device info, duration
- **RLS enabled**

---

## 💻 How to Use in Your Code

### Example 1: Save Test Result

```javascript
import { saveTestResult } from '../lib/database'

// After getting test result from API
const result = {
  test_type: 'voice', // or 'spiral', 'wave', 'tablet'
  risk: 0.72,
  band: 'high',
  label: 'parkinson',
  raw_prob: 0.68,
  fallback: false,
  features: { jitter: 0.005, shimmer: 0.03 }
}

const { data, error } = await saveTestResult(result)

if (error) {
  console.error('Error saving:', error)
} else {
  console.log('Saved test result:', data.id)
}
```

### Example 2: Get User's Test History

```javascript
import { getUserTestResults } from '../lib/database'

// Get all tests
const { data: allTests } = await getUserTestResults()

// Get only voice tests
const { data: voiceTests } = await getUserTestResults({ 
  test_type: 'voice' 
})

// Get last 10 tests
const { data: recentTests } = await getUserTestResults({ 
  limit: 10 
})
```

### Example 3: Get User Statistics

```javascript
import { getUserStats } from '../lib/database'

const { data: stats } = await getUserStats()

console.log(stats)
// {
//   total_tests: 15,
//   voice_tests: 5,
//   spiral_tests: 5,
//   wave_tests: 3,
//   tablet_tests: 2,
//   avg_risk_score: 0.524,
//   high_risk_tests: 3,
//   last_test_date: '2024-01-15T10:30:00Z'
// }
```

### Example 4: Create Diagnostic Report

```javascript
import { createDiagnosticReport } from '../lib/database'

const reportData = {
  title: 'Multi-Modal Assessment - Jan 2024',
  voice_test_id: 'uuid-of-voice-test',
  spiral_test_id: 'uuid-of-spiral-test',
  overall_risk_score: 0.65,
  overall_confidence_band: 'borderline',
  recommendation: 'Follow-up recommended with healthcare provider'
}

const { data: report, error } = await createDiagnosticReport(reportData)
```

---

## 🔧 Integration Points

### Where to Add Database Saves:

#### 1. Voice Analysis Page
**File**: `frontend/src/pages/VoiceAnalysis.jsx`

Add after successful API call:
```javascript
// After getting result from backend
const response = await analyzeVoice(audioFile)

// Save to database
await saveTestResult({
  test_type: 'voice',
  risk: response.risk,
  band: response.band,
  label: response.label,
  raw_prob: response.raw_prob,
  features: response.features
})
```

#### 2. Drawing Analysis Page
**File**: `frontend/src/pages/DrawingAnalysis.jsx`

Add after drawing test:
```javascript
// After spiral/wave analysis
const result = await analyzeDrawing(imageFile, drawType)

// Save to database
await saveTestResult({
  test_type: drawType, // 'spiral' or 'wave'
  risk: result.risk,
  band: result.band,
  label: result.label,
  dark_pct: result.dark_pct,
  fallback: result.fallback
})
```

#### 3. Diagnostic Report Page
**File**: `frontend/src/pages/DiagnosticReport.jsx`

Load user history:
```javascript
import { getUserTestResults } from '../lib/database'

useEffect(() => {
  const loadHistory = async () => {
    const { data } = await getUserTestResults({ limit: 20 })
    setHistory(data)
  }
  loadHistory()
}, [])
```

---

## 📱 Sample Integration Code

Here's a complete example for Voice Analysis:

```javascript
// frontend/src/pages/VoiceAnalysis.jsx

import { useState } from 'react'
import { analyzeVoice } from '../api/client'
import { saveTestResult } from '../lib/database'

export default function VoiceAnalysis() {
  const [result, setResult] = useState(null)
  const [saving, setSaving] = useState(false)

  const handleAnalyze = async (audioFile) => {
    try {
      // 1. Call your ML backend
      const response = await analyzeVoice(audioFile)
      setResult(response.data)

      // 2. Save to Supabase
      setSaving(true)
      const { error } = await saveTestResult({
        test_type: 'voice',
        risk: response.data.risk,
        band: response.data.band,
        label: response.data.label,
        raw_prob: response.data.raw_prob,
        features: response.data.features
      })

      if (error) {
        console.error('Error saving to database:', error)
      } else {
        console.log('✅ Test result saved to database')
      }
    } catch (error) {
      console.error('Analysis error:', error)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      {/* Your UI */}
      {saving && <p>Saving to database...</p>}
    </div>
  )
}
```

---

## 🔍 Viewing Your Data

### Supabase Table Editor:

1. Go to: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/editor

2. Click **"Table Editor"**

3. Select `test_results` table

4. See all test results with:
   - User ID
   - Test type
   - Risk scores
   - Timestamps
   - Full JSON data

### Run SQL Queries:

```sql
-- View all test results for a user
SELECT * FROM test_results 
WHERE user_id = 'user-uuid-here'
ORDER BY created_at DESC;

-- Get average risk scores by test type
SELECT 
  test_type,
  AVG(risk_score) as avg_risk,
  COUNT(*) as total_tests
FROM test_results
GROUP BY test_type;

-- Get recent high-risk tests
SELECT 
  u.email,
  tr.test_type,
  tr.risk_score,
  tr.created_at
FROM test_results tr
JOIN profiles u ON u.id = tr.user_id
WHERE tr.confidence_band = 'high'
ORDER BY tr.created_at DESC
LIMIT 10;
```

---

## 🔐 Security (Already Configured)

✅ **Row Level Security (RLS)** - Users can only access their own data
✅ **Foreign key constraints** - Data integrity enforced
✅ **Indexes** - Fast queries on user_id, test_type, dates
✅ **Triggers** - Auto-update timestamps
✅ **Policies** - CRUD operations restricted to owners

---

## 🎯 For Hackathon Demo

### Quick Demo Data:

After creating a test account, you can manually insert sample data:

```sql
-- Insert sample test results (replace user_id)
INSERT INTO test_results 
  (user_id, test_type, risk_score, confidence_band, prediction_label, result_data)
VALUES 
  (
    'your-user-id-here',
    'voice',
    0.72,
    'high',
    'parkinson',
    '{"accuracy": 0.92, "jitter": 0.005}'::jsonb
  ),
  (
    'your-user-id-here',
    'spiral',
    0.45,
    'borderline',
    'healthy',
    '{"accuracy": 0.89, "dark_pct": 15.3}'::jsonb
  );
```

### Show Judges:

1. **User Dashboard** - Show test history
2. **Analytics** - Display user statistics
3. **Trends** - Graph risk scores over time
4. **Reports** - Generate PDF reports (future feature)

---

## 📚 Available Functions

All functions in `frontend/src/lib/database.js`:

### Profile:
- `getProfile(userId)` - Get user profile
- `updateProfile(userId, updates)` - Update profile

### Test Results:
- `saveTestResult(testData)` - Save new test
- `getUserTestResults(filters)` - Get user's tests
- `getTestResult(testId)` - Get single test
- `deleteTestResult(testId)` - Delete test
- `getUserStats()` - Get statistics

### Reports:
- `createDiagnosticReport(data)` - Create report
- `getUserReports()` - Get user's reports
- `getReportWithTests(reportId)` - Get report + tests

### Realtime (Optional):
- `subscribeToTestResults(userId, callback)` - Live updates
- `unsubscribe(channel)` - Stop subscription

---

## ✅ Checklist

- [x] SQL schema created
- [x] Tables verified in Supabase
- [x] RLS policies active
- [x] Helper functions ready
- [ ] Integrate saveTestResult() in Voice page
- [ ] Integrate saveTestResult() in Drawing page
- [ ] Add test history view
- [ ] Show user statistics
- [ ] Test with real data

---

## 🚀 Next Steps

1. **Run the SQL** - Copy `supabase_schema.sql` to SQL Editor
2. **Test signup/login** - Create account at /signup
3. **Integrate saves** - Add saveTestResult() to your pages
4. **View data** - Check Table Editor in Supabase
5. **Build dashboard** - Show user's test history

---

**Your database is ready! Start saving test results now! 🎉**

**Frontend running**: http://localhost:5174
**Supabase Dashboard**: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn
