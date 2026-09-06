"""
NeuroScan AI — FastAPI backend
Run: python -m uvicorn backend.main:app --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import voice, drawing, tablet, report, meta, auth, gait, tapping

app = FastAPI(
    title="NeuroScan AI",
    description="Multi-modal Parkinson's Disease detection API",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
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
app.include_router(gait.router)
app.include_router(tapping.router)


@app.get("/")
async def root():
    return {"message": "NeuroScan AI API v2", "docs": "/docs"}
