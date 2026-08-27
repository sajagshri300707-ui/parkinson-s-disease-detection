from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from ..core.predict_drawing import predict_drawing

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
        return result
    except Exception as e:
        raise HTTPException(500, str(e))
