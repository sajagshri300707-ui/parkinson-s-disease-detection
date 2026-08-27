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

# ── HOG drawing model ─────────────────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "hog_model.pkl"), "rb") as f:
        hog_art = pickle.load(f)
    HOG_READY = True
except Exception as e:
    hog_art = None
    HOG_READY = False
    print(f"[models] HOG model not loaded: {e}")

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
    return {
        "voice":   round(sp_art["accuracy"] * 100, 1)  if SPEECH_READY  else None,
        "spiral":  round(hog_art["spiral"]["accuracy"] * 100, 0) if HOG_READY else None,
        "wave":    round(hog_art["wave"]["accuracy"] * 100, 0)   if HOG_READY else None,
        "tablet":  round(dr_art.get("kin_accuracy", dr_art.get("loo_accuracy", 0)) * 100, 0)
                   if DRAWING_READY else None,
    }
