from fastapi import APIRouter
from ..core.models import get_model_accuracies, SPEECH_READY, HOG_READY, DRAWING_READY

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/status")
async def status():
    return {
        "speech_ready":  SPEECH_READY,
        "hog_ready":     HOG_READY,
        "drawing_ready": DRAWING_READY,
        "accuracies":    get_model_accuracies(),
    }
