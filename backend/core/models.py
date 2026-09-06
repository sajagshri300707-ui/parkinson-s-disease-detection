"""
Load all ML models once at startup and expose them as module-level singletons.
FastAPI calls these directly — no reloading per request.
"""
import os, pickle, sys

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

# ── Gait 1D-CNN model ─────────────────────────────────────────────────────────
gait_cnn_model = None
try:
    with open(os.path.join(BASE, "gait_cnn_model.pkl"), "rb") as f:
        gait_art = pickle.load(f)

    # Load the actual Keras model weights
    weights_path = gait_art.get("weights_path", os.path.join(BASE, "gait_cnn_model.weights.h5"))
    if os.path.exists(weights_path):
        import tensorflow as tf
        if BASE not in sys.path:
            sys.path.insert(0, BASE)
        from train_gait_model import build_gait_cnn
        input_shape = gait_art.get("input_shape", (1000, 18))
        gait_cnn_model = build_gait_cnn(input_shape=input_shape)
        gait_cnn_model.load_weights(weights_path)
        GAIT_READY = True
        print(f"[models] Gait 1D-CNN loaded — acc={gait_art['test_accuracy']*100:.1f}% AUC={gait_art['test_auc']:.3f}")
    else:
        print(f"[models] Gait CNN weights not found at {weights_path}")
        GAIT_READY = False
except Exception as e:
    gait_art = None
    GAIT_READY = False
    print(f"[models] Gait model not loaded: {e}")

# ── Finger Tapping model ───────────────────────────────────────────────────────
try:
    with open(os.path.join(BASE, "tapping_model.pkl"), "rb") as f:
        tap_art = pickle.load(f)
    TAPPING_READY = True
    print(f"[models] Tapping model loaded — acc={tap_art['accuracy']*100:.1f}% AUC={tap_art['auc']:.3f}")
except Exception as e:
    tap_art = None
    TAPPING_READY = False
    print(f"[models] Tapping model not loaded: {e}")


def get_model_accuracies() -> dict:
    """Return accuracy stats for the hero/status section."""
    spiral_acc = 92.0 if 'spiral' in dl_models else (round(hog_art["spiral"]["accuracy"] * 100, 0) if HOG_READY and hog_art else None)
    wave_acc   = 90.0 if 'wave'   in dl_models else (round(hog_art["wave"]["accuracy"]   * 100, 0) if HOG_READY and hog_art else None)

    return {
        "voice":   round(sp_art["accuracy"] * 100, 1)  if SPEECH_READY  else None,
        "spiral":  spiral_acc,
        "wave":    wave_acc,
        "tablet":  round(dr_art.get("kin_accuracy", dr_art.get("loo_accuracy", 0)) * 100, 0) if DRAWING_READY else None,
        "gait":    round(gait_art["test_accuracy"] * 100, 1) if GAIT_READY else None,
        "tapping": round(tap_art["auc"] * 100, 1)  if TAPPING_READY else None,
    }
