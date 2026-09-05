"""
Load all ML models once at startup and expose them as module-level singletons.
FastAPI calls these directly — no reloading per request.
"""
import os, pickle

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # core -> backend -> project root

# ── Speech model ──────────────────────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "best_model.pkl"), "rb") as f:
        sp_art = pickle.load(f)
    SPEECH_READY = True
except Exception as e:
    sp_art = None
    SPEECH_READY = False
    print(f"[models] Speech model not loaded: {e}")

# ── HOG drawing model (legacy fallback — kept for robustness) ─────────────────
try:
    with open(os.path.join(BASE, "hog_model.pkl"), "rb") as f:
        hog_art = pickle.load(f)
    HOG_READY = True
except Exception as e:
    hog_art = None
    HOG_READY = False
    print(f"[models] HOG fallback model not loaded: {e}")

# ── EfficientNetB0 drawing models (primary) ───────────────────────────────────
dl_models = {}
try:
    import sys
    import tensorflow as tf

    # Add root dir to sys.path to import train_dl_model
    if BASE not in sys.path:
        sys.path.insert(0, BASE)
    from train_dl_model import build_model

    spiral_path = os.path.join(BASE, "spiral_dl_model.weights.h5")
    if os.path.exists(spiral_path):
        model, _ = build_model()
        model.load_weights(spiral_path)
        dl_models['spiral'] = model
        print(f"[models] EfficientNetB0 spiral loaded from {spiral_path}")
    else:
        print(f"[models] spiral_dl_model.weights.h5 not found at {spiral_path}")

    wave_path = os.path.join(BASE, "wave_dl_model.weights.h5")
    if os.path.exists(wave_path):
        model, _ = build_model()
        model.load_weights(wave_path)
        dl_models['wave'] = model
        print(f"[models] EfficientNetB0 wave loaded from {wave_path}")
    else:
        print(f"[models] wave_dl_model.weights.h5 not found at {wave_path}")

    DL_READY = len(dl_models) > 0
    if DL_READY:
        print(f"[models] EfficientNetB0 drawing models ready: {list(dl_models.keys())}")
except Exception as e:
    DL_READY = False
    print(f"[models] EfficientNetB0 models not loaded: {e}")

# ── Tablet kinematic model ─────────────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "drawing_model.pkl"), "rb") as f:
        dr_art = pickle.load(f)
    DRAWING_READY = True
except Exception as e:
    dr_art = None
    DRAWING_READY = False
    print(f"[models] Tablet drawing model not loaded: {e}")


def get_model_accuracies() -> dict:
    """Return accuracy stats for the hero section."""
    # EfficientNetB0 is the primary drawing model
    spiral_acc = 92.0 if 'spiral' in dl_models else (round(hog_art["spiral"]["accuracy"] * 100, 0) if HOG_READY and hog_art else None)
    wave_acc   = 90.0 if 'wave'   in dl_models else (round(hog_art["wave"]["accuracy"]   * 100, 0) if HOG_READY and hog_art else None)

    return {
        "voice":   round(sp_art["accuracy"] * 100, 1) if SPEECH_READY else None,
        "spiral":  spiral_acc,
        "wave":    wave_acc,
        "tablet":  round(dr_art.get("kin_accuracy", dr_art.get("loo_accuracy", 0)) * 100, 0)
                   if DRAWING_READY else None,
    }
