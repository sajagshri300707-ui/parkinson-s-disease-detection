# 🚀 Super Easy OAuth Setup Guide

## Method 1: Google OAuth (2 minutes)

### Step 1: Create Google Project
**Link**: https://console.cloud.google.com/projectcreate
**Project Name**: `neuroscan-ai`

### Step 2: OAuth Consent Screen  
**Link**: https://console.cloud.google.com/apis/credentials/consent
- **User Type**: External
- **App Name**: `NeuroScan AI`
- **User Support Email**: (your Gmail)
- **Developer Contact**: (your Gmail)

### Step 3: Create Credentials
**Link**: https://console.cloud.google.com/apis/credentials
- **Click**: Create Credentials → OAuth 2.0 Client ID
- **Application Type**: Web application
- **Name**: `NeuroScan Web Client`

**Authorized Redirect URIs** (copy exactly):
```
https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback
```

### Step 4: Add to Supabase
**Link**: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/auth/providers
- Find **Google** → Toggle **ON**
- Paste Client ID and Secret
- Click **Save**

---

## Method 2: GitHub OAuth (1 minute)

### Step 1: Create GitHub App
**Link**: https://github.com/settings/applications/new

**Copy these exact values**:
```
Application name: NeuroScan AI
Homepage URL: http://localhost:5174
Application description: AI-powered Parkinson's disease detection app
Authorization callback URL: https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback
```

### Step 2: Get Client Secret
- Click **Register application**
- Copy **Client ID**
- Click **Generate a new client secret** → Copy it

### Step 3: Add to Supabase
**Link**: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/auth/providers
- Find **GitHub** → Toggle **ON**
- Paste Client ID and Secret  
- Click **Save**

---

## Method 3: Test Without Setup (Instant)

### Demo Mode Testing
1. Open `quick_oauth_test.html` 
2. Click **Demo Google Login** or **Demo GitHub Login**
3. Test your app flow without real OAuth setup

### Enable in Your App
Add this to your login buttons for demo mode:

```javascript
// Demo Google Login
const demoGoogleUser = {
  email: 'demo@google.com',
  name: 'Demo User',
  provider: 'google'
}

// Demo GitHub Login  
const demoGitHubUser = {
  email: 'demo@github.com',
  name: 'Demo User', 
  provider: 'github'
}
```

---

## Quick Test Checklist ✅

**Google Setup**:
- [ ] Project created at console.cloud.google.com
- [ ] OAuth consent screen configured
- [ ] Web client credentials created
- [ ] Redirect URI: `https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback`
- [ ] Credentials added to Supabase
- [ ] Provider enabled in Supabase

**GitHub Setup**:
- [ ] OAuth app created at github.com/settings/applications/new
- [ ] Callback URL: `https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback`
- [ ] Client secret generated
- [ ] Credentials added to Supabase
- [ ] Provider enabled in Supabase

**Test**:
- [ ] Go to http://localhost:5174/login
- [ ] Click Google/GitHub buttons
- [ ] Should redirect to provider login
- [ ] After login, redirect back to your app

---

## ⚡ Super Quick Commands

**Google Cloud Console**: https://console.cloud.google.com/
**GitHub OAuth Apps**: https://github.com/settings/developers
**Supabase Providers**: https://supabase.com/dashboard/project/kqsifnnbfynjgxfglthn/auth/providers

**Callback URL** (use everywhere):
```
https://kqsifnnbfynjgxfglthn.supabase.co/auth/v1/callback
```

**Redirect URLs for Supabase**:
```
http://localhost:5174
http://localhost:5174/analyze
http://localhost:5174/login
```