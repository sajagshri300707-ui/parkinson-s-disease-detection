from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..core.fuse import fuse_scores

router = APIRouter(prefix="/api", tags=["report"])


class FuseRequest(BaseModel):
    voice:   Optional[float] = None
    spiral:  Optional[float] = None
    wave:    Optional[float] = None
    tablet:  Optional[float] = None
    gait:    Optional[float] = None
    tapping: Optional[float] = None


@router.post("/report/fused")
async def fused_report(body: FuseRequest):
    if all(v is None for v in [body.voice, body.spiral, body.wave, body.tablet, body.gait, body.tapping]):
        raise HTTPException(422, "Provide at least one modality score")
    return fuse_scores(
        voice=body.voice,
        spiral=body.spiral,
        wave=body.wave,
        tablet=body.tablet,
        gait=body.gait,
        tapping=body.tapping,
    )
