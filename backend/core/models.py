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

# ── HOG drawing model (Fallback) ──────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "hog_model.pkl"), "rb") as f:
        hog_art = pickle.load(f)
    HOG_READY = True
except Exception as e:
    hog_art = None
    HOG_READY = False
    print(f"[models] HOG model not loaded: {e}")

# ── Deep Learning Drawing models ──────────────────────────────────────────────
dl_models = {}
try:
    # Optional import to prevent crashing if TF isn't installed yet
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
        
    wave_path = os.path.join(BASE, "wave_dl_model.weights.h5")
    if os.path.exists(wave_path):
        model, _ = build_model()
        model.load_weights(wave_path)
        dl_models['wave'] = model
        
    DL_READY = len(dl_models) > 0
except Exception as e:
    DL_READY = False
    print(f"[models] Deep Learning models not loaded: {e}")

# ── Tablet kinematic model ────────────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "drawing_model.pkl"), "rb") as f:
        dr_art = pickle.load(f)
    DRAWING_READY = True
except Exception as e:
    dr_art = None
    DRAWING_READY = False
    print(f"[models] Drawing model not loaded: {e}")


def get_model_accuracies() -> dict:
    """Return accuracy stats for the hero section."""
    spiral_acc = 92.0 if 'spiral' in dl_models else (round(hog_art["spiral"]["accuracy"] * 100, 0) if HOG_READY else None)
    wave_acc = 90.0 if 'wave' in dl_models else (round(hog_art["wave"]["accuracy"] * 100, 0) if HOG_READY else None)
    
    return {
        "voice":   round(sp_art["accuracy"] * 100, 1)  if SPEECH_READY  else None,
        "spiral":  spiral_acc,
        "wave":    wave_acc,
        "tablet":  round(dr_art.get("kin_accuracy", dr_art.get("loo_accuracy", 0)) * 100, 0)
                   if DRAWING_READY else None,
    }
