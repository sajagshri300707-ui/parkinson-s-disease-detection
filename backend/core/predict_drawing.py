"""Drawing (spiral / wave) prediction — extracted from app.py."""
import io
import numpy as np
import cv2
from PIL import Image
from skimage import feature as skfeature

from .models import hog_art, HOG_READY, dl_models, DL_READY  # HOG kept as internal fallback only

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
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    
    # 1. Upscale resolution (512x512) so ink width abnormalities get smoothed out during final downscale
    proc = cv2.resize(gray, (512, 512), interpolation=cv2.INTER_CUBIC)
    
    # 2. Original Adaptive Background Subtraction (Black-Hat filter)
    # Scaled the kernel up proportionally to match the 512x512 resolution (from 51 to 101)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (101, 101))
    blackhat = cv2.morphologyEx(proc, cv2.MORPH_BLACKHAT, kernel)
    
    # 3. Normalize intensities so strokes are consistently bright (0-255)
    norm = cv2.normalize(blackhat, None, 0, 255, cv2.NORM_MINMAX)
    
    # 4. Invert back so background is white and strokes are black
    final = 255 - norm
    
    # 5. Resize down to DL model input size (224x224)
    # INTER_AREA is best for downsampling, it anti-aliases and smooths the ink width
    final = cv2.resize(final, (224, 224), interpolation=cv2.INTER_AREA)
    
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
    from .gradcam import make_gradcam_heatmap, generate_overlay, generate_base64_image
    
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
    
    # Generate Heatmap and Base64 images
    try:
        heatmap = make_gradcam_heatmap(x, model)
        overlay_b64 = generate_overlay(normalized_img, heatmap)
        original_b64 = generate_base64_image(normalized_img)
    except Exception as e:
        print(f"GradCAM Error: {e}")
        overlay_b64 = None
        original_b64 = None
        
    telemetry = {
        "gradcam_b64": overlay_b64,
        "original_b64": original_b64,
        "dark_pct": round(dark_pct, 1),
        "ink_density": round(dark_pct, 1),
        "model_certainty": round(abs(float(prob) - 0.5) * 200, 1) # 0 to 100 scale
    }
    
    return float(prob), float(prob), telemetry

def predict_drawing(file_bytes: bytes, draw_type: str = "spiral") -> dict:
    """
    Run Drawing prediction, defaulting to Deep Learning if available.
    Now implements an ensemble approach for DL: averages Spiral and Wave model predictions.
    """
    fallback_used = False
    telemetry = {}
    
    if DL_READY and "spiral" in dl_models and "wave" in dl_models:
        risk_s, raw_prob_s, tel_s = _predict_dl(file_bytes, "spiral")
        risk_w, raw_prob_w, tel_w = _predict_dl(file_bytes, "wave")
        
        # Ensemble fusion: average the probabilities
        risk = (risk_s + risk_w) / 2.0
        raw_prob = risk
        draw_type_label = f"ensemble ({draw_type})"
        
        # Merge telemetry (favoring the requested draw_type if possible)
        telemetry = tel_s if draw_type == "spiral" else tel_w
        telemetry["spiral_risk"] = risk_s
        telemetry["wave_risk"] = risk_w
        telemetry["ensemble_risk"] = risk
    elif DL_READY and draw_type in dl_models:
        risk, raw_prob, telemetry = _predict_dl(file_bytes, draw_type)
        draw_type_label = draw_type
        telemetry["ensemble_risk"] = risk
    else:
        fallback_used = True
        # If falling back to HOG, we'll also try to ensemble if both exist
        if HOG_READY and "spiral" in hog_art and "wave" in hog_art:
            risk_s, raw_prob_s, dark_pct = _predict_hog(file_bytes, "spiral")
            risk_w, raw_prob_w, _ = _predict_hog(file_bytes, "wave")
            risk = (risk_s + risk_w) / 2.0
            raw_prob = risk
            draw_type_label = f"ensemble ({draw_type})"
        else:
            risk, raw_prob, dark_pct = _predict_hog(file_bytes, draw_type)
            draw_type_label = draw_type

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
        "dark_pct":  telemetry.get("dark_pct", 0),
        "draw_type": draw_type_label,
        "fallback":  fallback_used,
        "telemetry": telemetry
    }
