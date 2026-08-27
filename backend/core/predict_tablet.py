"""Tablet kinematic prediction — extracted from app.py."""
import numpy as np
import pandas as pd

from .models import dr_art, DRAWING_READY


def predict_tablet(content: str) -> dict:
    """
    Parse tablet .txt file content and run kinematic model.
    content: raw text from the uploaded .txt file
    """
    if not DRAWING_READY:
        raise RuntimeError("Drawing model not loaded. Run train_drawing_model.py first.")

    # ── Parse rows ────────────────────────────────────────────────────────────
    rows = []
    for line in content.strip().split("\n"):
        parts = line.strip().split(";")
        if len(parts) >= 6:
            try:
                rows.append({
                    "x":         float(parts[0]),
                    "y":         float(parts[1]),
                    "button":    int(parts[2]),
                    "pressure":  float(parts[3]),
                    "tilt":      float(parts[4]),
                    "timestamp": float(parts[5]),
                })
            except Exception:
                pass

    if len(rows) < 5:
        raise ValueError("Insufficient data points in tablet file (need ≥ 5 rows).")

    df = pd.DataFrame(rows)
    x  = df["x"].values
    y  = df["y"].values
    pr = df["pressure"].values
    ts = df["timestamp"].values

    dt   = np.diff(ts)
    dt   = np.where(dt == 0, 1e-3, dt)
    dx   = np.diff(x)
    dy   = np.diff(y)
    vel  = np.sqrt(dx**2 + dy**2) / dt
    acc  = np.abs(np.diff(vel)) / dt[1:] if len(vel) > 1 else np.array([0.0])
    jerk = np.abs(np.diff(acc)) / dt[2:] if len(acc) > 1 else np.array([0.0])
    ang  = np.arctan2(dy, dx + 1e-9)
    ang_ch = np.abs(np.diff(np.unwrap(ang)))
    tp   = float(np.sum(np.sqrt(dx**2 + dy**2)))
    dd   = float(np.sqrt((x[-1] - x[0])**2 + (y[-1] - y[0])**2) + 1e-9)

    if len(vel) > 10:
        vn   = vel - np.mean(vel)
        ac   = np.correlate(vn, vn, mode="full")
        ac   = ac[len(ac) // 2:]
        ac  /= (ac[0] + 1e-9)
        vc1  = float(ac[1]) if len(ac) > 1 else 0.0
        vc5  = float(ac[5]) if len(ac) > 5 else 0.0
    else:
        vc1 = vc5 = 0.0

    kin = {
        "pressure_mean":      float(np.mean(pr)),
        "pressure_std":       float(np.std(pr)),
        "pressure_min":       float(np.min(pr)),
        "pressure_max":       float(np.max(pr)),
        "pressure_range":     float(np.max(pr) - np.min(pr)),
        "pressure_cv":        float(np.std(pr) / (np.mean(pr) + 1e-9)),
        "vel_mean":           float(np.mean(vel)),
        "vel_std":            float(np.std(vel)),
        "vel_max":            float(np.max(vel)),
        "vel_cv":             float(np.std(vel) / (np.mean(vel) + 1e-9)),
        "vel_p25":            float(np.percentile(vel, 25)),
        "vel_p75":            float(np.percentile(vel, 75)),
        "acc_mean":           float(np.mean(acc)),
        "acc_std":            float(np.std(acc)),
        "acc_max":            float(np.max(acc)),
        "acc_cv":             float(np.std(acc) / (np.mean(acc) + 1e-9)),
        "jerk_mean":          float(np.mean(jerk)),
        "jerk_std":           float(np.std(jerk)),
        "jerk_max":           float(np.max(jerk)),
        "angle_change_mean":  float(np.mean(ang_ch)),
        "angle_change_std":   float(np.std(ang_ch)),
        "angle_change_max":   float(np.max(ang_ch)),
        "smoothness_ratio":   tp / dd,
        "vel_autocorr_1":     vc1,
        "vel_autocorr_5":     vc5,
        "x_range":            float(np.max(x) - np.min(x)),
        "y_range":            float(np.max(y) - np.min(y)),
        "aspect_ratio":       float((np.max(x) - np.min(x)) / (np.max(y) - np.min(y) + 1e-9)),
        "total_duration":     float(ts[-1] - ts[0]),
        "num_points":         float(len(df)),
    }

    kin_cols = dr_art.get("kin_cols", list(kin.keys()))
    vec      = np.array([[kin.get(c, 0.0) for c in kin_cols]])

    kin_model = dr_art["kin_model"]
    prob      = kin_model.predict_proba(vec)[0]
    pred      = int(kin_model.predict(vec)[0])
    risk      = float(prob[1])
    label     = "parkinson" if pred == 1 else "healthy"

    # Key metrics for display
    display_metrics = {
        "Velocity Mean":      round(kin["vel_mean"], 3),
        "Velocity CV":        round(kin["vel_cv"], 3),
        "Pressure Mean":      round(kin["pressure_mean"], 3),
        "Pressure CV":        round(kin["pressure_cv"], 3),
        "Jerk Mean":          round(kin["jerk_mean"], 3),
        "Smoothness Ratio":   round(kin["smoothness_ratio"], 3),
        "Angle Change Mean":  round(kin["angle_change_mean"], 3),
        "Duration (s)":       round(kin["total_duration"], 2),
    }

    # ── Time series for frontend charts ──────────────────────────────────────
    # Downsample velocity to ~200 points
    step_v = max(1, len(vel) // 200)
    vel_series = [round(float(v), 4) for v in vel[::step_v]]
    t_series   = [round(float(t), 3) for t in ts[1:][::step_v]]

    # Downsample pressure to ~200 points
    step_p = max(1, len(pr) // 200)
    pr_series  = [round(float(p), 4) for p in pr[::step_p]]
    tp_series  = [round(float(t), 3) for t in ts[::step_p]]

    # X/Y stroke path (downsampled to 300 points)
    step_xy = max(1, len(x) // 300)
    stroke_x = [round(float(v), 2) for v in x[::step_xy]]
    stroke_y = [round(float(v), 2) for v in y[::step_xy]]

    return {
        "label":    label,
        "risk":     risk,
        "confidence": float(prob[pred]),
        "metrics":  display_metrics,
        "n_points": len(df),
        "velocity_series":  {"times": t_series,  "values": vel_series},
        "pressure_series":  {"times": tp_series, "values": pr_series},
        "stroke_path":      {"x": stroke_x, "y": stroke_y},
    }
