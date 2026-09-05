from fastapi import APIRouter
from ..core.models import get_model_accuracies, SPEECH_READY, DL_READY, DRAWING_READY  # v2

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/status")
async def status():
    return {
        "speech_ready":   SPEECH_READY,
        "drawing_ready":  DL_READY,        # EfficientNetB0 spiral + wave
        "tablet_ready":   DRAWING_READY,   # kinematic tablet model
        "accuracies":     get_model_accuracies(),
    }
