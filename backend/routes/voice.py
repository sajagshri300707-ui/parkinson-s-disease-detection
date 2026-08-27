from fastapi import APIRouter, UploadFile, File, HTTPException
from ..core.predict_voice import predict_voice

router = APIRouter(prefix="/api/analyse", tags=["voice"])


@router.post("/voice")
async def analyse_voice(file: UploadFile = File(...)):
    allowed = {"wav", "mp3", "ogg", "flac", "m4a"}
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported format: {ext}. Use {allowed}")
    try:
        data = await file.read()
        result = predict_voice(data, suffix=f".{ext}")
        return result
    except Exception as e:
        raise HTTPException(500, str(e))
