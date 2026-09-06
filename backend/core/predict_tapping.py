"""
Finger Tapping prediction — tap timestamps → features → classifier.
The feature extraction function is shared with train_tapping_model.py.
"""
import numpy as np
from .models import tap_art, TAPPING_READY


FEATURE_NAMES = [
    "mean_tap_rate", "mean_iti", "std_iti", "cv_iti",
    "iti_decrement", "amplitude_mean", "amplitude_cv",
    "amplitude_decrement", "freeze_pct", "dominant_freq",
    "rhythm_regularity", "asymmetry"
]


def extract_tapping_features(taps: list, duration_s: float = 20.0) -> dict:
    """
    Extract 12 clinical features from raw tap event list.
    taps: list of dicts, each with:
        - 'timestamp': float ms since test start
        - 'x': float screen x
        - 'y': float screen y
        - 'hand': 'left' | 'right'
    """
    if len(taps) < 4:
        return {k: 0.0 for k in FEATURE_NAMES}

    timestamps = np.array([t['timestamp'] for t in taps], dtype=float)
    timestamps = np.sort(timestamps)
    iti = np.diff(timestamps)
    iti = iti[iti > 0]
    if len(iti) < 2:
        iti = np.array([250.0, 260.0])

    actual_duration = (timestamps[-1] - timestamps[0]) / 1000.0
    if actual_duration < 0.1:
        actual_duration = duration_s
    mean_tap_rate = len(taps) / actual_duration
    mean_iti  = float(np.mean(iti))
    std_iti   = float(np.std(iti))
    cv_iti    = std_iti / (mean_iti + 1e-9)

    if len(iti) >= 4:
        iti_decrement = float(np.polyfit(np.arange(len(iti), dtype=float), iti, 1)[0])
    else:
        iti_decrement = 0.0

    coords = np.array([[t.get('x', 0), t.get('y', 0)] for t in taps], dtype=float)
    if coords.shape[0] >= 2 and np.max(np.abs(coords)) > 0:
        amp = np.sqrt(np.sum(np.diff(coords, axis=0)**2, axis=1))
        amplitude_mean = float(np.mean(amp))
        amplitude_cv   = float(np.std(amp) / (np.mean(amp) + 1e-9))
        amplitude_decrement = float(np.polyfit(np.arange(len(amp), dtype=float), amp, 1)[0]) if len(amp) >= 4 else 0.0
    else:
        amplitude_mean = amplitude_cv = amplitude_decrement = 0.0

    freeze_pct = float(np.mean(iti > 500) * 100)

    try:
        from scipy.fft import fft, fftfreq
        n = len(iti)
        if n >= 8:
            yf = np.abs(fft(iti - np.mean(iti))[:n//2])
            xf = fftfreq(n, d=mean_iti / 1000.0)[:n//2]
            dominant_freq = float(xf[np.argmax(yf[1:]) + 1]) if len(xf) > 1 else mean_tap_rate
        else:
            dominant_freq = mean_tap_rate
    except Exception:
        dominant_freq = mean_tap_rate

    try:
        from scipy.stats import entropy as sp_entropy
        hist, _ = np.histogram(iti, bins=min(10, len(iti)//2 + 1))
        hist = hist / hist.sum()
        iti_entropy = float(sp_entropy(hist + 1e-9))
        rhythm_regularity = 1.0 - (iti_entropy / (float(np.log(len(hist))) + 1e-9))
    except Exception:
        rhythm_regularity = 0.5

    left_c  = sum(1 for t in taps if t.get('hand') == 'left')
    right_c = sum(1 for t in taps if t.get('hand') == 'right')
    total_c = left_c + right_c
    asymmetry = abs(left_c - right_c) / total_c if total_c > 0 else 0.0

    return {
        "mean_tap_rate":       round(mean_tap_rate, 4),
        "mean_iti":            round(mean_iti, 4),
        "std_iti":             round(std_iti, 4),
        "cv_iti":              round(cv_iti, 4),
        "iti_decrement":       round(iti_decrement, 4),
        "amplitude_mean":      round(amplitude_mean, 4),
        "amplitude_cv":        round(amplitude_cv, 4),
        "amplitude_decrement": round(amplitude_decrement, 4),
        "freeze_pct":          round(freeze_pct, 4),
        "dominant_freq":       round(dominant_freq, 4),
        "rhythm_regularity":   round(rhythm_regularity, 4),
        "asymmetry":           round(asymmetry, 4),
    }


def predict_tapping(taps: list, duration_s: float = 20.0, demographics: dict = None) -> dict:
    """
    Run finger tapping classification.
    taps: list of tap event dicts (see extract_tapping_features)
    duration_s: test duration in seconds
    demographics: optional dict with age, gender, height, etc.
    """
    if not TAPPING_READY:
        raise RuntimeError("Tapping model not loaded. Run train_tapping_model.py first.")

    if len(taps) < 4:
        raise ValueError("Too few taps recorded — minimum 4 taps required.")

    features = extract_tapping_features(taps, duration_s)
    feat_vec = np.array([[features[k] for k in FEATURE_NAMES]], dtype=float)

    feat_scaled = tap_art["scaler"].transform(feat_vec)
    prob = tap_art["model"].predict_proba(feat_scaled)[0]
    risk = float(prob[1])
    label = "parkinson" if risk >= 0.5 else "healthy"

    if risk >= 0.65:
        band = "high"
    elif risk >= 0.45:
        band = "borderline"
    else:
        band = "low"

    # Clinical reference ranges for display
    feature_refs = {
        "mean_tap_rate":       {"ref": "4–6 taps/sec",   "normal": features["mean_tap_rate"] >= 3.5},
        "mean_iti":            {"ref": "< 280ms",         "normal": features["mean_iti"] <= 280},
        "cv_iti":              {"ref": "< 0.20",          "normal": features["cv_iti"] <= 0.20},
        "iti_decrement":       {"ref": "< 2ms/tap",       "normal": features["iti_decrement"] <= 2.0},
        "amplitude_mean":      {"ref": "> 140px",         "normal": features["amplitude_mean"] >= 140},
        "amplitude_decrement": {"ref": "> −1.0",          "normal": features["amplitude_decrement"] >= -1.0},
        "freeze_pct":          {"ref": "< 2%",            "normal": features["freeze_pct"] <= 2.0},
        "rhythm_regularity":   {"ref": "> 0.70",          "normal": features["rhythm_regularity"] >= 0.70},
        "asymmetry":           {"ref": "< 0.15",          "normal": features["asymmetry"] <= 0.15},
    }

    return {
        "label":        label,
        "risk":         risk,
        "band":         band,
        "raw_prob":     risk,
        "features":     features,
        "feature_refs": feature_refs,
        "n_taps":       len(taps),
        "duration_s":   round(duration_s, 2),
        "tap_rate_display": f"{features['mean_tap_rate']:.1f} taps/sec",
    }
