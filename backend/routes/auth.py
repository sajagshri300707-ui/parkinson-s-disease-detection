from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from supabase import create_client

router = APIRouter(prefix="/auth", tags=["auth"])

# Temporary hardcoded values — move to .env after it works
SUPABASE_URL = "https://kqsifnnbfynjgxfglthn.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imtxc2lmbm5iZnluamd4ZmdsdGhuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODgxMDYxNjAsImV4cCI6MjEwMzY4MjE2MH0.4gLXMZ29dYn78Dz3Z1LdlITx6gfD-b-O3kMUp7YJKvY"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

class AuthRequest(BaseModel):
    email: str
    password: str

@router.post("/register")
async def register(req: AuthRequest):
    try:
        response = supabase.auth.sign_up({
            "email": req.email,
            "password": req.password
        })
        return {
            "message": "Account created! Check your email to confirm.",
            "user": response.user.email if response.user else None
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login")
async def login(req: AuthRequest):
    try:
        response = supabase.auth.sign_in_with_password({
            "email": req.email,
            "password": req.password
        })
        return {
            "token": response.session.access_token,
            "user": {
                "email": response.user.email,
                "id": str(response.user.id)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid email or password")