# 🚀 NeuroScan AI - Complete Setup Guide After Clone

## ⚡ Quick Start (5 Minutes)

After cloning this repository, follow these exact steps to get everything working:

---

## 📋 **Step 1: Install Python Dependencies**

```bash
# Navigate to project directory
cd neuroscan-ai

# Install Python packages
pip install -r requirements.txt

# Additional ML packages (if needed)
pip install tensorflow scikit-learn numpy pandas librosa opencv-python
```

---

## 📋 **Step 2: Install Frontend Dependencies**

```bash
# Navigate to frontend
cd frontend

# Install Node.js packages
npm install

# Go back to root
cd ..
```

---

## 📋 **Step 3: Configure Environment Variables**

### **Backend Environment (.env)**
Create `backend/.env` with:
```env
# Supabase Configuration
SUPABASE_URL=https://kqsifnnbfynjgxfglthn.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imtxc2lmbm5iZnluamd4ZmdsdGhuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODgxMDYxNjAsImV4cCI6MjEwMzY4MjE2MH0.4gLXMZ29dYn78Dz3Z1LdlITx6gfD-b-O3kMUp7YJKvY

# API Configuration
API_HOST=localhost
API_PORT=8000
DEBUG=True
```

### **Frontend Environment (.env)**
Create `frontend/.env` with:
```env
# Supabase Configuration
VITE_SUPABASE_URL=https://kqsifnnbfynjgxfglthn.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imtxc2lmbm5iZnluamd4ZmdsdGhuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODgxMDYxNjAsImV4cCI6MjEwMzY4MjE2MH0.4gLXMZ29dYn78Dz3Z1LdlITx6gfD-b-O3kMUp7YJKvY

# API Configuration
VITE_API_URL=http://localhost:8000
```

---

## 📋 **Step 4: Verify ML Models**

Check if model files exist:
```bash
# Check model files
ls -la *.pkl

# Expected files:
# - best_model.pkl (11.5MB)
# - drawing_model.pkl (5.1MB) 
# - hog_model.pkl (0.7MB)
```

**If models are missing**: Download them from the releases or contact the maintainer.

---

## 📋 **Step 5: Setup Database**

### **Option A: Use Existing Supabase (Recommended)**
The app is already configured to use the existing Supabase project. No setup needed!

### **Option B: Setup Your Own Supabase**
1. Create Supabase project: https://supabase.com
2. Run SQL scripts in this order:
   - `supabase_schema.sql`
   - `supabase_safe_setup.sql`
3. Update environment variables with your credentials

---

## 🚀 **Step 6: Run the Application**

### **Terminal 1: Start Backend**
```bash
# From project root
python -m uvicorn backend.main:app --reload --port 8000
```

### **Terminal 2: Start Frontend**
```bash
# From frontend directory
cd frontend
npm run dev
```

### **Access Application**
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## 🧪 **Step 7: Test Everything**

### **Test ML Models**
```bash
# Test voice analysis
curl -X POST "http://localhost:8000/analyze/voice" -H "Content-Type: multipart/form-data" -F "file=@test_audio.wav"

# Test drawing analysis  
curl -X POST "http://localhost:8000/analyze/drawing" -H "Content-Type: multipart/form-data" -F "file=@test_image.jpg"
```

### **Test Authentication**
1. Go to http://localhost:5173/login
2. Try email signup/login
3. Test Google OAuth (if configured)
4. Test GitHub OAuth (if configured)

---

## 🔧 **Troubleshooting**

### **Issue 1: "Module not found" errors**
```bash
# Reinstall dependencies
pip install -r requirements.txt
cd frontend && npm install
```

### **Issue 2: Model loading errors**
```bash
# Check model files exist and have correct permissions
ls -la *.pkl
```

### **Issue 3: Database connection errors**
- Verify `.env` files are created with correct credentials
- Check Supabase project is active
- Test database connection in Supabase dashboard

### **Issue 4: Port conflicts**
```bash
# Kill processes using ports
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

netstat -ano | findstr :5173  
taskkill /PID <PID> /F
```

### **Issue 5: CORS errors**
- Ensure backend is running on port 8000
- Check API_URL in frontend `.env` matches backend URL

---

## 📊 **Expected System Requirements**

### **Software Requirements**
- **Python**: 3.8+ (recommended 3.10+)
- **Node.js**: 16+ (recommended 18+)
- **npm**: 8+
- **Git**: Latest version

### **Hardware Requirements**
- **RAM**: 4GB minimum (8GB recommended)
- **Storage**: 2GB free space
- **CPU**: Any modern processor

### **Browser Requirements**
- **Chrome**: 90+
- **Firefox**: 88+
- **Safari**: 14+
- **Edge**: 90+

---

## 🎯 **Architecture Overview**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   Database      │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (Supabase)    │
│   Port: 5173    │    │   Port: 8000    │    │   Cloud         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
        │                       │                       │
        │                       │                       │
        ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   UI/UX         │    │  ML Models      │    │  User Data      │
│   Components    │    │  • Voice        │    │  • Profiles     │
│   • Login       │    │  • Drawing      │    │  • Test Results │
│   • Analysis    │    │  • Tablet       │    │  • Reports      │
│   • Dashboard   │    │  • Fusion       │    │  • Sessions     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

## 🎉 **Success Indicators**

✅ **Backend Running**: Visit http://localhost:8000/docs - should show FastAPI documentation
✅ **Frontend Running**: Visit http://localhost:5173 - should show NeuroScan AI interface  
✅ **ML Models Working**: Voice/Drawing analysis returns predictions
✅ **Database Connected**: User signup/login works
✅ **Authentication Working**: OAuth login redirects properly

---

## 📞 **Need Help?**

If you're still having issues:

1. **Check logs** in terminal for error messages
2. **Verify environment variables** are set correctly  
3. **Ensure all dependencies** are installed
4. **Test internet connection** for Supabase access
5. **Check file permissions** for model files

**Common first-time setup time: 5-10 minutes**
**If following this guide exactly, everything should work perfectly!** 🚀