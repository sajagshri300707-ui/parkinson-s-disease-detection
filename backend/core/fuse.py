"""Fuse multiple modality scores into one diagnostic report."""
from typing import Optional


# Weights reflect each modality's AUC on validation set
WEIGHTS = {
    "voice":   0.25,   # AUC 0.904
    "spiral":  0.15,   # AUC 0.772
    "wave":    0.15,   # AUC 0.811
    "tablet":  0.20,   # AUC ~0.95 (LOO)
    "gait":    0.15,   # AUC ~0.92 (gaitpdb)
    "tapping": 0.10,   # AUC ~0.90 (mPower-based)
}


def fuse_scores(
    voice:   Optional[float] = None,
    spiral:  Optional[float] = None,
    wave:    Optional[float] = None,
    tablet:  Optional[float] = None,
    gait:    Optional[float] = None,
    tapping: Optional[float] = None,
) -> dict:
    """
    Weighted average of available modality scores.
    Returns fused risk + per-modality breakdown.
    """
    scores = {}
    if voice   is not None: scores["voice"]   = float(voice)
    if spiral  is not None: scores["spiral"]  = float(spiral)
    if wave    is not None: scores["wave"]    = float(wave)
    if tablet  is not None: scores["tablet"]  = float(tablet)
    if gait    is not None: scores["gait"]    = float(gait)
    if tapping is not None: scores["tapping"] = float(tapping)

    if not scores:
        return {"error": "No modality scores provided"}

    total_w = sum(WEIGHTS[k] for k in scores)
    fused   = sum(WEIGHTS[k] * v for k, v in scores.items()) / total_w

    n_agree_pos = sum(1 for v in scores.values() if v >= 0.5)
    n_agree_neg = sum(1 for v in scores.values() if v < 0.5)
    n_total     = len(scores)

    if n_agree_pos == n_total:
        agreement = "full_positive"
    elif n_agree_neg == n_total:
        agreement = "full_negative"
    elif n_agree_pos > n_agree_neg:
        agreement = "majority_positive"
    else:
        agreement = "majority_negative"

    if fused >= 0.65:
        risk_level = "high"
    elif fused >= 0.45:
        risk_level = "moderate"
    else:
        risk_level = "low"

    return {
        "fused_risk":   round(fused, 4),
        "risk_level":   risk_level,
        "label":        "parkinson" if fused >= 0.5 else "healthy",
        "agreement":    agreement,
        "n_modalities": n_total,
        "scores":       scores,
        "weights_used": {k: round(WEIGHTS[k] / total_w, 3) for k in scores},
    }
