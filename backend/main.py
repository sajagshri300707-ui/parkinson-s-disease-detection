"""
NeuroScan AI — FastAPI backend
Run: uvicorn backend.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import voice, drawing, tablet, report, meta, auth

app = FastAPI(
    title="NeuroScan AI",
    description="Multi-modal Parkinson's Disease detection API",
    version="1.0.0",
)

# Allow React dev server (port 5173) and production build
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(voice.router)
app.include_router(drawing.router)
app.include_router(tablet.router)
app.include_router(report.router)
app.include_router(meta.router)
app.include_router(auth.router)


@app.get("/")
async def root():
    return {"message": "NeuroScan AI API", "docs": "/docs"}

# Trigger reload
