"""
Drawing (spiral / wave) prediction — extracted from app.py.

Deep Learning Model Architecture:
- Frozen EfficientNetB0 backbone (pretrained on ImageNet)
- Trainable classifier head: 1,281 parameters
- Input: 224×224 RGB images with adaptive preprocessing
- Output: Binary classification (Parkinson's vs Healthy)
"""
import io
import numpy as np
import cv2
from PIL import Image
from skimage import feature as skfeature

from .models import hog_art, HOG_READY, dl_models, DL_READY

def _apply_calibration(raw_prob: float, art: dict) -> float:
    cal_obj = art.get("cal_obj")
    if cal_obj is None:
        iso = art.get("iso")
        return float(iso.predict([raw_prob])[0]) if iso is not None else float(raw_prob)
    kind, obj = cal_obj
    if kind == "iso":
        return float(obj.predict([raw_prob])[0])
    if kind == "lr":
        return float(obj.predict_proba(np.array([[raw_prob]]))[0, 1])
    return float(raw_prob)

def normalize_drawing(img_bgr):
    """
    Adaptive Preprocessing Pipeline to eliminate domain shift.
    Handles varied lighting (shadows) and digital inks (pure colors).
    """
    # 1. Grayscale
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    
    # 2. Normalize resolution to a standard size for consistent morphological operations
    proc = cv2.resize(gray, (256, 256))
    
    # 3. Adaptive Background Subtraction (Black-Hat filter)
    # Extracts dark strokes on light background natively.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (51, 51))
    blackhat = cv2.morphologyEx(proc, cv2.MORPH_BLACKHAT, kernel)
    
    # 4. Normalize intensities so strokes are consistently bright (0-255)
    norm = cv2.normalize(blackhat, None, 0, 255, cv2.NORM_MINMAX)
    
    # 5. Invert back so background is white and strokes are black
    final = 255 - norm
    
    # 6. Resize to DL model input size (224x224)
    final = cv2.resize(final, (224, 224))
    
    # Convert to 3 channels for EfficientNet
    final_rgb = cv2.cvtColor(final, cv2.COLOR_GRAY2RGB)
    return final_rgb

def _predict_hog(file_bytes: bytes, draw_type: str) -> dict:
    if not HOG_READY:
        raise RuntimeError("HOG model not loaded.")
    art = hog_art.get(draw_type)
    if not art:
        raise RuntimeError(f"No model for draw_type='{draw_type}'")

    pil_img = Image.open(io.BytesIO(file_bytes))
    img = np.array(pil_img.convert("RGB"))
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    ink = 255 - np.min(img, axis=2)
    gray = ink.astype(np.float32)
    p99 = np.percentile(gray, 99)
    if p99 > 0:
        gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:
        gray = gray.astype(np.uint8)

    gray = cv2.resize(gray, (200, 200))
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    dark_pct = float((thresh == 255).mean() * 100)

    hog_vec = skfeature.hog(
        thresh, orientations=9, pixels_per_cell=(10, 10),
        cells_per_block=(2, 2), transform_sqrt=True, block_norm="L1"
    )
    feat = hog_vec.reshape(1, -1)

    scaler = art.get("scaler")
    if scaler is not None:
        feat = scaler.transform(feat)

    raw_prob = art["model"].predict_proba(feat)[0][1]
    cal_prob = _apply_calibration(raw_prob, art)

    return float(cal_prob), float(raw_prob), dark_pct

def _predict_dl(file_bytes: bytes, draw_type: str) -> dict:
    from tensorflow.keras.applications.efficientnet import preprocess_input
    import os
    
    model = dl_models[draw_type]
    pil_img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
    img = np.array(pil_img)
    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    
    # 1. Apply Adaptive Preprocessing
    normalized_img = normalize_drawing(img_bgr)
    
    # Optional: Save diagnostics for development
    try:
        debug_dir = os.path.join(os.path.dirname(__file__), "..", "..", "debug_images")
        os.makedirs(debug_dir, exist_ok=True)
        cv2.imwrite(os.path.join(debug_dir, "original.jpg"), img_bgr)
        cv2.imwrite(os.path.join(debug_dir, "normalized.jpg"), normalized_img)
    except Exception:
        pass
        
    # 2. Expand dims and run prediction
    x = np.expand_dims(normalized_img, axis=0)
    x = preprocess_input(x)
    prob = model.predict(x, verbose=0)[0][0]
    
    # 3. For dark_pct, we compute it on the normalized image for consistency
    gray_norm = cv2.cvtColor(normalized_img, cv2.COLOR_RGB2GRAY)
    ink = 255 - gray_norm
    thresh = cv2.threshold(ink.astype(np.uint8), 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    dark_pct = float((thresh == 255).mean() * 100)
    
    return float(prob), float(prob), dark_pct

def predict_drawing(file_bytes: bytes, draw_type: str = "spiral") -> dict:
    """
    Run Drawing prediction, defaulting to Deep Learning if available.
    """
    fallback_used = False
    if DL_READY and draw_type in dl_models:
        risk, raw_prob, dark_pct = _predict_dl(file_bytes, draw_type)
    else:
        fallback_used = True
        risk, raw_prob, dark_pct = _predict_hog(file_bytes, draw_type)

    label = "parkinson" if risk >= 0.5 else "healthy"

    # Confidence band
    if risk >= 0.58:
        band = "high"
    elif risk <= 0.38:
        band = "low"
    else:
        band = "borderline"
    return {
        "label":     label,
        "risk":      risk,
        "band":      band,
        "raw_prob":  raw_prob,
        "dark_pct":  round(dark_pct, 1),
        "draw_type": draw_type,
        "fallback":  fallback_used,
    }
