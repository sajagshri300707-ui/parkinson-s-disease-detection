# 🔐 Supabase Authentication Setup Guide

## ✅ What's Been Configured

Your NeuroScan AI app is now fully integrated with Supabase for authentication and database!

### Files Created/Modified:

1. ✅ **`frontend/.env`** - Supabase credentials added
2. ✅ **`frontend/src/lib/supabase.js`** - Supabase client and auth helpers
3. ✅ **`frontend/src/context/AuthContext.jsx`** - React auth context provider
4. ✅ **`frontend/src/components/ProtectedRoute.jsx`** - Route protection
5. ✅ **`frontend/src/pages/Login.jsx`** - Updated with real auth
6. ✅ **`frontend/src/pages/Signup.jsx`** - New signup page
7. ✅ **`frontend/src/components/Navbar.jsx`** - Added sign out button
8. ✅ **`frontend/src/App.jsx`** - Auth provider and protected routes

---

## 🚀 Quick Start

### Your Supabase Credentials (Already Configured):
```
Project URL: https://kqsifnnbfynjgxfglthn.supabase.co
Project ID:  kqsifnnbfynjgxfglthn
Anon Key:    eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Available Routes:
- **`/`** or **`/login`** - Login page
- **`/signup`** - Signup page
- **`/analyze`** - Protected dashboard (requires login)
- **`/analyze/drawing`** - Drawing analysis (protected)
- **`/analyze/report`** - Report (protected)

---

## 📋 Supabase Dashboard Setup

### Step 1: Enable Email Authentication

1. Go to: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn
2. Click **Authentication** in left sidebar
3. Go to **Providers** tab
4. Find **Email** provider
5. Make sure it's **ENABLED** ✅
6. Configure these settings:
   ```
   ✅ Enable Email provider
   ✅ Confirm email (recommended for production)
   ⚠️ For testing: DISABLE "Confirm email" temporarily
   ```

### Step 2: Enable OAuth Providers (Google & GitHub)

#### Enable Google OAuth:
1. In **Authentication** → **Providers**
2. Find **Google** and click to expand
3. Enable it and add:
   - **Client ID** (from Google Cloud Console)
   - **Client Secret** (from Google Cloud Console)
4. Add authorized redirect URL:
   ```
   https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback
   ```

#### Enable GitHub OAuth:
1. In **Authentication** → **Providers**
2. Find **GitHub** and click to expand
3. Enable it and add:
   - **Client ID** (from GitHub OAuth App)
   - **Client Secret** (from GitHub OAuth App)
4. Add authorized callback URL:
   ```
   https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback
   ```

### Step 3: Configure Site URL

1. Go to **Authentication** → **URL Configuration**
2. Set **Site URL**:
   ```
   http://localhost:5173
   ```
3. Add **Redirect URLs**:
   ```
   http://localhost:5173/analyze
   http://localhost:5173/login
   ```

### Step 4: Email Templates (Optional)

1. Go to **Authentication** → **Email Templates**
2. Customize:
   - **Confirm signup** email
   - **Magic Link** email
   - **Reset password** email

---

## 🗃️ Database Setup

### Create User Profiles Table

Run this SQL in your Supabase SQL Editor:

```sql
-- Create profiles table
CREATE TABLE profiles (
  id UUID REFERENCES auth.users ON DELETE CASCADE PRIMARY KEY,
  email TEXT,
  full_name TEXT,
  avatar_url TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable Row Level Security
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Create policies
CREATE POLICY "Users can view their own profile"
  ON profiles FOR SELECT
  USING (auth.uid() = id);

CREATE POLICY "Users can update their own profile"
  ON profiles FOR UPDATE
  USING (auth.uid() = id);

-- Create function to handle user creation
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.profiles (id, email, full_name)
  VALUES (NEW.id, NEW.email, NEW.raw_user_meta_data->>'full_name');
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Create trigger for new user signup
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
```

### Create Test Results Table (Optional)

Store user test results:

```sql
-- Create test_results table
CREATE TABLE test_results (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID REFERENCES auth.users ON DELETE CASCADE NOT NULL,
  test_type TEXT NOT NULL, -- 'voice', 'drawing', 'tablet'
  risk_score FLOAT NOT NULL,
  confidence_band TEXT, -- 'low', 'borderline', 'high'
  result_data JSONB, -- Store full result details
  created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Enable RLS
ALTER TABLE test_results ENABLE ROW LEVEL SECURITY;

-- Create policies
CREATE POLICY "Users can view their own results"
  ON test_results FOR SELECT
  USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own results"
  ON test_results FOR INSERT
  WITH CHECK (auth.uid() = user_id);

-- Create index for faster queries
CREATE INDEX test_results_user_id_idx ON test_results(user_id);
CREATE INDEX test_results_created_at_idx ON test_results(created_at DESC);
```

---

## 🧪 Testing the Integration

### Test 1: Email Signup
1. Go to http://localhost:5173/signup
2. Enter email and password
3. Click "Create Account"
4. **If email confirmation is enabled**: Check email for verification link
5. **If email confirmation is disabled**: Automatically signed in
6. Should redirect to `/analyze`

### Test 2: Email Login
1. Go to http://localhost:5173/login
2. Enter credentials
3. Click "Sign In"
4. Should redirect to `/analyze`

### Test 3: OAuth Login
1. Go to http://localhost:5173/login
2. Click "Google" or "GitHub" button
3. Complete OAuth flow
4. Should redirect back to `/analyze`

### Test 4: Protected Routes
1. Sign out
2. Try accessing http://localhost:5173/analyze directly
3. Should redirect to `/login` ✅

### Test 5: Sign Out
1. Sign in
2. Look for your email in navbar
3. Click "Sign Out"
4. Should redirect to `/login`

---

## 🔧 How It Works

### Authentication Flow:

```
1. User visits /analyze (protected)
   ↓
2. ProtectedRoute checks if user is authenticated
   ↓
3. If NO → Redirect to /login
   ↓
4. User signs in with email/password or OAuth
   ↓
5. Supabase creates session
   ↓
6. AuthContext updates user state
   ↓
7. User redirected to /analyze
   ↓
8. ProtectedRoute allows access
```

### Session Management:

- **Sessions persist** in localStorage
- **Auto-refresh** tokens before expiry
- **Session checked** on app load
- **Auth state** synchronized across tabs

---

## 📝 Usage in Your Components

### Get Current User:

```jsx
import { useAuth } from '../context/AuthContext'

function MyComponent() {
  const { user, session, loading } = useAuth()
  
  if (loading) return <div>Loading...</div>
  
  return (
    <div>
      <p>Email: {user?.email}</p>
      <p>User ID: {user?.id}</p>
    </div>
  )
}
```

### Sign In:

```jsx
const { signIn } = useAuth()

const handleLogin = async () => {
  const { data, error } = await signIn(email, password)
  if (error) console.error(error)
}
```

### Sign Out:

```jsx
const { signOut } = useAuth()

const handleLogout = async () => {
  await signOut()
  navigate('/login')
}
```

### OAuth Login:

```jsx
const { signInWithOAuth } = useAuth()

const handleGoogleLogin = async () => {
  await signInWithOAuth('google')
}
```

---

## 🎯 For Your Hackathon

### Recommended Configuration:

#### For Demo/Testing:
```
✅ Email provider: ENABLED
⚠️ Confirm email: DISABLED (for quick testing)
✅ Allow email signup: ENABLED
✅ Site URL: http://localhost:5173
```

#### For Production/Judging:
```
✅ Email provider: ENABLED
✅ Confirm email: ENABLED (security)
✅ OAuth providers: Google + GitHub (professional)
✅ Site URL: Your deployed URL
```

### Quick Demo Setup (5 minutes):

1. **Disable email confirmation** (for quick testing)
   - Authentication → Providers → Email
   - Uncheck "Confirm email"
   - Save

2. **Test the flow**:
   - Signup at /signup
   - Immediately get access
   - Test all 3 modalities
   - Show judges the results

3. **Create test accounts** beforehand:
   ```
   test1@neuroscan.ai / password123
   test2@neuroscan.ai / password123
   ```

---

## 🔒 Security Best Practices

### Already Implemented:
✅ Row Level Security (RLS) on database
✅ Environment variables for credentials
✅ Protected routes with auth check
✅ Secure token refresh
✅ Session persistence
✅ HTTPS-only in production

### Additional Recommendations:
- Enable email confirmation in production
- Set up rate limiting (Supabase has this built-in)
- Use strong password requirements
- Implement 2FA (optional, but impressive)
- Add CAPTCHA on signup (prevents bots)

---

## 🐛 Troubleshooting

### Issue: "Invalid API key"
**Solution**: Check `.env` file has correct `VITE_SUPABASE_ANON_KEY`

### Issue: "Email not confirmed"
**Solution**: 
1. Disable email confirmation in Supabase dashboard, OR
2. Check email for confirmation link

### Issue: "Redirect URL not allowed"
**Solution**: 
1. Go to Authentication → URL Configuration
2. Add your redirect URLs:
   - `http://localhost:5173/analyze`
   - `http://localhost:5173/login`

### Issue: OAuth not working
**Solution**:
1. Make sure provider is enabled in Supabase
2. Add OAuth credentials (Client ID + Secret)
3. Configure callback URL in OAuth provider (Google/GitHub)

### Issue: User can't access protected routes
**Solution**: Check browser console for auth errors

---

## 📊 Viewing Your Users

### Supabase Dashboard:
1. Go to **Authentication** → **Users**
2. See all registered users
3. View user metadata
4. Manually verify emails
5. Delete test users

### Useful SQL Queries:

```sql
-- View all users with profiles
SELECT 
  u.id, 
  u.email, 
  u.created_at,
  p.full_name
FROM auth.users u
LEFT JOIN profiles p ON p.id = u.id
ORDER BY u.created_at DESC;

-- Count users by provider
SELECT 
  raw_user_meta_data->>'provider' as provider,
  COUNT(*) as user_count
FROM auth.users
GROUP BY provider;
```

---

## ✅ Checklist Before Hackathon

- [ ] Email authentication working
- [ ] Signup flow tested
- [ ] Login flow tested
- [ ] Protected routes working
- [ ] Sign out working
- [ ] OAuth providers configured (optional)
- [ ] Test accounts created
- [ ] Database tables created
- [ ] Email templates customized (optional)
- [ ] Demo script prepared

---

## 🚀 Next Steps

1. **Test everything** thoroughly
2. **Create test accounts** for demo
3. **Store user test results** in database (optional)
4. **Add user dashboard** showing past results (optional)
5. **Deploy to production** before hackathon

---

## 📚 Resources

- [Supabase Auth Docs](https://supabase.com/docs/guides/auth)
- [Supabase React Guide](https://supabase.com/docs/guides/getting-started/tutorials/with-react)
- [Row Level Security](https://supabase.com/docs/guides/auth/row-level-security)

---

**Your Supabase integration is complete and ready! 🎉**

**Test it now**: http://localhost:5173/signup
