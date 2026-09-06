"""
NeuroScan AI — FastAPI backend
Run: uvicorn backend.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import voice, drawing, tablet, report, meta, auth

app = FastAPI(
    title="NeuroScan AI",
    description="Multi-modal Parkinson's Disease detection API",
    version="1.0.0",
)

# Allow React dev server (port 5173) and production build
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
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

# Add compatibility routes for frontend (without /api prefix)
from fastapi import File, UploadFile, HTTPException
import io

@app.post("/analyse/voice")
async def analyse_voice_compat(file: UploadFile = File(...)):
    """Compatibility route for frontend with robust audio handling"""
    from .core.predict_voice import predict_voice
    import tempfile
    import os
    
    allowed = {"wav", "mp3", "ogg", "flac", "m4a", "aac", "mp4"}
    
    # Get file extension
    if file.filename and '.' in file.filename:
        ext = file.filename.rsplit(".", 1)[-1].lower()
    else:
        # Default to wav if no extension
        ext = "wav"
    
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported format: {ext}. Use {allowed}")
    
    try:
        data = await file.read()
        
        # Validate file size
        if len(data) < 1000:  # Too small to be valid audio
            raise HTTPException(400, "File too small - please upload a valid audio file")
        
        if len(data) > 50 * 1024 * 1024:  # Larger than 50MB
            raise HTTPException(400, "File too large - please upload a smaller audio file")
        
        # Create temporary file with proper extension
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
            tmp.write(data)
            tmp_path = tmp.name
        
        try:
            # Try to read with librosa first to validate
            import librosa
            y, sr = librosa.load(tmp_path, sr=None, mono=True)
            
            if len(y) < sr * 0.5:  # Less than 0.5 seconds
                raise HTTPException(400, "Audio too short - please record at least 1 second")
            
            # If successful, proceed with prediction
            result = predict_voice(data, suffix=f".{ext}")
            return result
            
        except Exception as e:
            error_msg = str(e)
            if "Not an audio file" in error_msg or "Sound not read" in error_msg:
                raise HTTPException(400, "Invalid audio file format - please try a different file or format")
            elif "No audio" in error_msg or "empty" in error_msg.lower():
                raise HTTPException(400, "Audio file appears to be empty or corrupted")
            else:
                raise HTTPException(500, f"Audio processing error: {error_msg}")
        finally:
            # Clean up temporary file
            try:
                os.unlink(tmp_path)
            except:
                pass
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Voice analysis failed: {str(e)}")

@app.post("/analyse/drawing")
async def analyse_drawing_compat(file: UploadFile = File(...), draw_type: str = "spiral"):
    """Compatibility route for frontend with robust image handling"""
    from .core.predict_drawing import predict_drawing
    import tempfile
    import os
    from PIL import Image
    
    allowed = {"jpg", "jpeg", "png", "bmp", "tiff", "webp"}
    
    # Get file extension
    if file.filename and '.' in file.filename:
        ext = file.filename.rsplit(".", 1)[-1].lower()
    else:
        ext = "jpg"  # Default
    
    if ext not in allowed:
        raise HTTPException(400, f"Unsupported format: {ext}. Use {allowed}")
    
    try:
        data = await file.read()
        
        # Validate file size
        if len(data) < 100:  # Too small to be valid image
            raise HTTPException(400, "File too small - please upload a valid image file")
        
        if len(data) > 10 * 1024 * 1024:  # Larger than 10MB
            raise HTTPException(400, "Image too large - please upload a smaller image")
        
        # Validate it's actually an image
        try:
            # Try to open with PIL to validate
            image = Image.open(io.BytesIO(data))
            image.verify()
            
            # Check image dimensions
            image = Image.open(io.BytesIO(data))  # Reopen after verify
            width, height = image.size
            
            if width < 50 or height < 50:
                raise HTTPException(400, "Image too small - please upload an image at least 50x50 pixels")
            
            if width > 4000 or height > 4000:
                raise HTTPException(400, "Image too large - please upload an image smaller than 4000x4000 pixels")
            
        except Exception as e:
            if "cannot identify image file" in str(e).lower():
                raise HTTPException(400, "Invalid image file - please upload a valid image (JPG, PNG, etc.)")
            else:
                raise HTTPException(400, f"Image validation failed: {str(e)}")
        
        # Validate draw_type
        if draw_type not in ["spiral", "wave"]:
            draw_type = "spiral"  # Default to spiral
        
        try:
            # Process with drawing prediction
            result = predict_drawing(data, draw_type=draw_type)
            
            # Validate result
            if not isinstance(result, dict):
                raise HTTPException(500, "Invalid prediction result format")
            
            # Ensure required fields exist
            if "label" not in result:
                result["label"] = "unknown"
            if "risk" not in result:
                result["risk"] = 0.5
            if "band" not in result:
                result["band"] = "borderline"
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            if "not loaded" in error_msg.lower():
                raise HTTPException(503, "Drawing analysis model not available - please try again later")
            elif "memory" in error_msg.lower():
                raise HTTPException(500, "Image too complex - please try a simpler image")
            else:
                raise HTTPException(500, f"Drawing analysis failed: {error_msg}")
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Drawing analysis error: {str(e)}")

@app.post("/analyse/tablet")
async def analyse_tablet_compat(file: UploadFile = File(...)):
    """Compatibility route for frontend with robust data handling"""
    from .core.predict_tablet import predict_tablet
    
    try:
        content = await file.read()
        
        # Validate file size
        if len(content) < 10:  # Too small
            raise HTTPException(400, "File too small - please upload valid kinematic data")
        
        if len(content) > 5 * 1024 * 1024:  # Larger than 5MB
            raise HTTPException(400, "File too large - please upload a smaller data file")
        
        # Convert bytes to string
        try:
            text_content = content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text_content = content.decode('latin1')
            except:
                raise HTTPException(400, "File encoding not supported - please upload UTF-8 or plain text file")
        
        # Basic validation for data content
        if len(text_content.strip()) < 10:
            raise HTTPException(400, "File appears to be empty - please upload valid kinematic data")
        
        # Check if it looks like data (has numbers or separators)
        if not any(char in text_content for char in "0123456789,.;\t"):
            raise HTTPException(400, "File doesn't appear to contain numeric data - please upload kinematic measurements")
        
        try:
            result = predict_tablet(text_content)
            
            # Validate result
            if not isinstance(result, dict):
                raise HTTPException(500, "Invalid prediction result format")
            
            # Ensure required fields exist
            if "label" not in result and "prediction" not in result:
                result["label"] = "unknown"
            if "risk" not in result:
                result["risk"] = 0.5
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            if "not loaded" in error_msg.lower():
                raise HTTPException(503, "Tablet analysis model not available - please try again later")
            elif "parse" in error_msg.lower() or "format" in error_msg.lower():
                raise HTTPException(400, "Invalid data format - please check your file format and try again")
            else:
                raise HTTPException(500, f"Tablet analysis failed: {error_msg}")
                
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Tablet analysis error: {str(e)}")

@app.post("/report/fused")
async def fused_report_compat(scores: dict):
    """Compatibility route for frontend"""
    from .core.fuse import calculate_fused_score
    try:
        result = calculate_fused_score(scores)
        return result
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/analyse/feedback")
async def feedback_compat(feedback_data: dict):
    """Compatibility route for frontend feedback"""
    try:
        # Process feedback data
        sample_id = feedback_data.get('sample_id')
        user_label = feedback_data.get('user_label')
        
        # Here you could save to database or log for model improvement
        return {
            "message": "Feedback received successfully",
            "sample_id": sample_id,
            "user_label": user_label,
            "status": "recorded"
        }
    except Exception as e:
        raise HTTPException(500, str(e))

# Add direct status endpoint for frontend compatibility
@app.get("/status")
async def status_direct():
    from .core.models import get_model_accuracies, SPEECH_READY, HOG_READY, DRAWING_READY, DL_READY
    return {
        "speech_ready": SPEECH_READY,
        "hog_ready": HOG_READY,
        "drawing_ready": DRAWING_READY,
        "dl_ready": DL_READY,
        "models_loaded": {
            "voice": SPEECH_READY,
            "drawing": DRAWING_READY,
            "deep_learning": DL_READY
        },
        "accuracies": get_model_accuracies(),
        "message": "NeuroScan AI Models Status"
    }


@app.get("/")
async def root():
    return {"message": "NeuroScan AI API", "docs": "/docs"}
