from fastapi import APIRouter
from ..core.models import (
    get_model_accuracies,
    SPEECH_READY, DL_READY, DRAWING_READY, GAIT_READY, TAPPING_READY
)

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/status")
async def status():
    return {
        "speech_ready":  SPEECH_READY,
        "drawing_ready": DL_READY,       # EfficientNetB0 spiral + wave
        "tablet_ready":  DRAWING_READY,  # kinematic tablet model
        "gait_ready":    GAIT_READY,     # 1D-CNN gait model
        "tapping_ready": TAPPING_READY,  # finger tapping classifier
        "accuracies":    get_model_accuracies(),
    }
