from fastapi import APIRouter, UploadFile, File, HTTPException
from ..core.predict_tablet import predict_tablet

router = APIRouter(prefix="/api/analyse", tags=["tablet"])


@router.post("/tablet")
async def analyse_tablet(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".txt"):
        raise HTTPException(400, "Only .txt tablet files are supported")
    try:
        raw = await file.read()
        content = raw.decode("utf-8", errors="ignore")
        result = predict_tablet(content)
        return result
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))
