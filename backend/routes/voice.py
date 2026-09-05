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
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        err_msg = str(e)
        if "internal error" in err_msg.lower() or "decode" in err_msg.lower() or "praat" in err_msg.lower():
            raise HTTPException(400, "Could not decode audio file. It may be corrupted or use an unsupported codec.")
        raise HTTPException(500, err_msg)
