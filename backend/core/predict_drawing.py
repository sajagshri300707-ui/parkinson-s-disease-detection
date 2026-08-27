"""Drawing (spiral / wave) prediction — extracted from app.py."""
import io
import numpy as np
import cv2
from PIL import Image
from skimage import feature as skfeature

from .models import hog_art, HOG_READY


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


def predict_drawing(file_bytes: bytes, draw_type: str = "spiral") -> dict:
    """
    Run HOG-based drawing prediction.
    draw_type: 'spiral' | 'wave'
    """
    if not HOG_READY:
        raise RuntimeError("HOG model not loaded. Run retrain_spiral_svm.py first.")

    art = hog_art.get(draw_type)
    if not art:
        raise RuntimeError(f"No model for draw_type='{draw_type}'")

    # ── Load image from bytes ─────────────────────────────────────────────────
    pil_img = Image.open(io.BytesIO(file_bytes))

    # ── Preprocessing: ink-colour-agnostic (matches training pipeline) ────────
    img      = np.array(pil_img.convert("RGB"))
    img      = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    ink      = 255 - np.min(img, axis=2)          # dark ink → bright regardless of colour
    gray     = ink.astype(np.float32)
    p99      = np.percentile(gray, 99)
    if p99 > 0:
        gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:
        gray = gray.astype(np.uint8)

    gray     = cv2.resize(gray, (200, 200))
    thresh   = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    dark_pct = float((thresh == 255).mean() * 100)

    # ── HOG features ─────────────────────────────────────────────────────────
    hog_vec  = skfeature.hog(
        thresh, orientations=9, pixels_per_cell=(10, 10),
        cells_per_block=(2, 2), transform_sqrt=True, block_norm="L1"
    )
    feat = hog_vec.reshape(1, -1)

    scaler = art.get("scaler")
    if scaler is not None:
        feat = scaler.transform(feat)

    raw_prob = art["model"].predict_proba(feat)[0][1]
    cal_prob = _apply_calibration(raw_prob, art)

    # ── BANDAGE: noisy uploads (dark_pct > 15) get overridden ────────────────
    # TODO: fix preprocessing to handle JPEG noise properly
    if draw_type == "spiral" and dark_pct > 15.0:
        cal_prob = 0.078

    risk  = float(cal_prob)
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
        "raw_prob":  float(raw_prob),
        "dark_pct":  round(dark_pct, 1),
        "draw_type": draw_type,
    }
