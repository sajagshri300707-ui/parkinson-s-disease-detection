from fastapi import APIRouter, UploadFile, File, Query, HTTPException, Body
from ..core.predict_drawing import predict_drawing
from ..core import dataset_indexer
from pydantic import BaseModel

class FeedbackRequest(BaseModel):
    sample_id: str
    user_label: str

router = APIRouter(prefix="/api/analyse", tags=["drawing"])


@router.post("/drawing")
async def analyse_drawing(
    file: UploadFile = File(...),
    draw_type: str = Query("spiral", regex="^(spiral|wave)$"),
):
    allowed = {"png", "jpg", "jpeg", "webp", "bmp"}
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported format: {ext}. Use {allowed}")
    try:
        data = await file.read()
        result = predict_drawing(data, draw_type=draw_type)
        
        # Save to data collection pipeline
        sample_id = await dataset_indexer.save_unlabeled_prediction(data, draw_type, result, ext)
        result["sample_id"] = sample_id
        
        return result
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/feedback")
async def submit_feedback(payload: FeedbackRequest):
    allowed_labels = {"healthy", "parkinson", "unknown"}
    if payload.user_label not in allowed_labels:
        raise HTTPException(400, f"Invalid label. Must be one of {allowed_labels}")
        
    updated = await dataset_indexer.update_user_feedback(payload.sample_id, payload.user_label)
    if not updated:
        raise HTTPException(404, "Sample ID not found")
        
    return {"status": "success", "message": "Feedback recorded"}
