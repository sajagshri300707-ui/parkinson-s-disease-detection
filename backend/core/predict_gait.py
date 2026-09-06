"""
Gait prediction — video → MediaPipe Pose → gait features → 1D-CNN.
Falls back to handcrafted feature classifier if CNN weights not available.
"""
import os, io, sys, tempfile
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from .models import gait_art, GAIT_READY, gait_cnn_model


SAMPLE_RATE = 100   # gaitpdb was 100 Hz — mediapipe pose we treat as 30fps video


# ── Gait feature extraction from MediaPipe landmarks ──────────────────────────

def extract_pose_features(landmarks_sequence: list) -> dict:
    """
    Extract gait features from a sequence of MediaPipe Pose landmark frames.

    landmarks_sequence: list of frames, each frame is a dict:
        { landmark_id: {x, y, z, visibility} }
        Key landmark IDs used:
          23 = left hip, 24 = right hip
          25 = left knee, 26 = right knee
          27 = left ankle, 28 = right ankle
          15 = left wrist, 16 = right wrist
          11 = left shoulder, 12 = right shoulder

    Returns dict of clinical gait features.
    """
    if len(landmarks_sequence) < 10:
        return _empty_features()

    frames = landmarks_sequence
    n = len(frames)
    fps = 30.0   # assumed video frame rate

    def get_pt(frame, idx):
        lm = frame.get(idx, {})
        return np.array([lm.get('x', 0.0), lm.get('y', 0.0)], dtype=float)

    # Extract ankle Y positions over time (for step detection)
    l_ankle_y = np.array([get_pt(f, 27)[1] for f in frames])
    r_ankle_y = np.array([get_pt(f, 28)[1] for f in frames])

    # Normalize to [0,1] range per session
    y_range = max(np.ptp(l_ankle_y), np.ptp(r_ankle_y), 1e-6)
    l_an = (l_ankle_y - l_ankle_y.mean()) / y_range
    r_an = (r_ankle_y - r_ankle_y.mean()) / y_range

    # ── Cadence via peak detection ──────────────────────────────────────────
    from scipy.signal import find_peaks
    l_peaks, _ = find_peaks(-l_an, distance=int(fps * 0.25), prominence=0.02)
    r_peaks, _ = find_peaks(-r_an, distance=int(fps * 0.25), prominence=0.02)
    total_steps = len(l_peaks) + len(r_peaks)
    duration_s  = n / fps
    cadence     = total_steps / duration_s * 60  # steps/min (normal ~100–120)

    # ── Stride time & variability ───────────────────────────────────────────
    all_peaks = sorted(np.concatenate([l_peaks, r_peaks]))
    if len(all_peaks) >= 3:
        step_intervals = np.diff(all_peaks) / fps        # seconds
        mean_stride    = float(np.mean(step_intervals))
        stride_cv      = float(np.std(step_intervals) / (mean_stride + 1e-9))
    else:
        mean_stride, stride_cv = 0.5, 0.5

    # ── Step height (lift amplitude) ────────────────────────────────────────
    if len(l_peaks) >= 2:
        l_lift = np.mean([abs(l_an[p]) for p in l_peaks])
    else:
        l_lift = 0.0
    if len(r_peaks) >= 2:
        r_lift = np.mean([abs(r_an[p]) for p in r_peaks])
    else:
        r_lift = 0.0
    mean_step_height = float((l_lift + r_lift) / 2.0)

    # ── Arm swing amplitude & asymmetry ────────────────────────────────────
    l_wrist_y = np.array([get_pt(f, 15)[1] for f in frames])
    r_wrist_y = np.array([get_pt(f, 16)[1] for f in frames])
    l_shoulder_y = np.array([get_pt(f, 11)[1] for f in frames])
    r_shoulder_y = np.array([get_pt(f, 12)[1] for f in frames])

    # Arm swing = wrist movement relative to shoulder
    l_arm_swing = float(np.std(l_wrist_y - l_shoulder_y))
    r_arm_swing = float(np.std(r_wrist_y - r_shoulder_y))
    arm_swing_mean       = (l_arm_swing + r_arm_swing) / 2.0
    arm_swing_asymmetry  = abs(l_arm_swing - r_arm_swing) / (arm_swing_mean + 1e-9)

    # ── Trunk sway (lateral oscillation of midpoint of hips) ───────────────
    l_hip_x = np.array([get_pt(f, 23)[0] for f in frames])
    r_hip_x = np.array([get_pt(f, 24)[0] for f in frames])
    trunk_x = (l_hip_x + r_hip_x) / 2.0
    trunk_sway = float(np.std(trunk_x))

    # ── Step symmetry index ─────────────────────────────────────────────────
    if len(l_peaks) > 0 and len(r_peaks) > 0:
        step_sym = abs(len(l_peaks) - len(r_peaks)) / (len(l_peaks) + len(r_peaks))
    else:
        step_sym = 0.5

    # ── Freeze index (power ratio — high:low frequency in ankle signal) ────
    from scipy.signal import welch
    combined = (l_an + r_an) / 2.0
    if len(combined) >= 64:
        freqs, psd = welch(combined, fs=fps, nperseg=min(64, len(combined)//2))
        hi_pow  = np.sum(psd[(freqs >= 3) & (freqs <= 8)])
        lo_pow  = np.sum(psd[(freqs >= 0.5) & (freqs < 3)])
        freeze_index = float(hi_pow / (lo_pow + 1e-9))
    else:
        freeze_index = 0.0

    return {
        "cadence":              round(float(cadence), 2),
        "mean_stride_s":        round(float(mean_stride), 4),
        "stride_cv":            round(float(stride_cv), 4),
        "step_height":          round(float(mean_step_height), 4),
        "arm_swing_mean":       round(float(arm_swing_mean), 4),
        "arm_swing_asymmetry":  round(float(arm_swing_asymmetry), 4),
        "trunk_sway":           round(float(trunk_sway), 4),
        "step_symmetry":        round(float(step_sym), 4),
        "freeze_index":         round(float(freeze_index), 4),
        "n_steps":              total_steps,
        "duration_s":           round(float(duration_s), 2),
    }


def _empty_features() -> dict:
    return {
        "cadence": 0.0, "mean_stride_s": 0.0, "stride_cv": 1.0,
        "step_height": 0.0, "arm_swing_mean": 0.0, "arm_swing_asymmetry": 1.0,
        "trunk_sway": 0.0, "step_symmetry": 1.0, "freeze_index": 0.0,
        "n_steps": 0, "duration_s": 0.0,
    }


def _extract_landmarks_from_video(video_bytes: bytes) -> list:
    """
    Run MediaPipe Pose on video bytes.
    Returns list of per-frame landmark dicts.
    """
    try:
        import mediapipe as mp
        import cv2
    except ImportError as e:
        raise RuntimeError(
            f"MediaPipe not installed: {e}. Run: pip install mediapipe opencv-python"
        )

    # Write to temp file
    suffix = ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(video_bytes)
        tmp_path = tmp.name

    mp_pose = mp.solutions.pose
    frames_data = []

    try:
        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            raise ValueError("Could not open video file. Check format (mp4/mov/avi).")

        with mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as pose:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = pose.process(frame_rgb)

                if result.pose_landmarks:
                    lm_dict = {}
                    for idx, lm in enumerate(result.pose_landmarks.landmark):
                        lm_dict[idx] = {
                            "x": float(lm.x),
                            "y": float(lm.y),
                            "z": float(lm.z),
                            "visibility": float(lm.visibility),
                        }
                    frames_data.append(lm_dict)

        cap.release()
    finally:
        os.unlink(tmp_path)

    return frames_data


def _cnn_predict(frames_data: list, demographics: dict = None) -> float:
    """
    Run the 1D-CNN on raw force-equivalent signals derived from pose.
    Falls back to handcrafted feature model if CNN not available.
    """
    if not GAIT_READY:
        raise RuntimeError("Gait model not loaded. Run train_gait_model.py first.")

    # Build pseudo force signal from ankle positions (18-channel equivalent)
    # We use 16 ankle/knee/hip channels + 2 totals, resampled to WIN_LEN
    WIN_LEN = gait_art.get("window_len", 1000)
    n_ch    = gait_art.get("n_channels", 18)

    if len(frames_data) < 30:
        raise ValueError("Video too short — need at least 1 second of walking.")

    # Extract all pose landmark Y coordinates as signal channels
    key_landmarks = [23, 24, 25, 26, 27, 28, 11, 12, 13, 14, 15, 16, 0, 11, 27, 28, 27, 28]
    channels = []
    for lm_id in key_landmarks[:n_ch]:
        ch = np.array([f.get(lm_id, {}).get('y', 0.0) for f in frames_data], dtype=float)
        channels.append(ch)

    # Resample each channel to WIN_LEN
    from scipy.signal import resample
    signal_matrix = np.stack([
        resample(ch, WIN_LEN) for ch in channels
    ], axis=1)   # (WIN_LEN, n_ch)

    # Normalize using training scaler
    scaler = gait_art["scaler"]
    signal_norm = scaler.transform(signal_matrix)   # (WIN_LEN, n_ch)
    x = signal_norm[np.newaxis, :, :]               # (1, WIN_LEN, n_ch)

    # Run CNN
    prob = float(gait_cnn_model.predict(x, verbose=0)[0][0])
    return prob


def predict_gait(video_bytes: bytes, demographics: dict = None) -> dict:
    """
    Full gait analysis pipeline.
    video_bytes: raw video file bytes (mp4/mov/avi)
    demographics: optional dict (age, gender, height_cm)
    """
    if not GAIT_READY:
        raise RuntimeError("Gait model not loaded. Run train_gait_model.py first.")

    # Step 1: Extract pose landmarks
    frames_data = _extract_landmarks_from_video(video_bytes)
    if len(frames_data) < 20:
        raise ValueError(
            f"Only {len(frames_data)} frames with pose detected. "
            "Ensure person is clearly visible in side view."
        )

    # Step 2: Extract handcrafted features (for display + demographics)
    features = extract_pose_features(frames_data)

    # Step 3: CNN prediction
    try:
        cnn_risk = _cnn_predict(frames_data, demographics)
    except Exception as e:
        print(f"[gait] CNN predict failed, using feature heuristic: {e}")
        # Fallback: heuristic from features
        cnn_risk = _heuristic_risk(features)

    # Step 4: Demographic adjustment
    risk = _adjust_for_demographics(cnn_risk, demographics)

    label = "parkinson" if risk >= 0.5 else "healthy"
    if risk >= 0.65:
        band = "high"
    elif risk >= 0.45:
        band = "borderline"
    else:
        band = "low"

    # Clinical reference ranges
    feature_refs = {
        "cadence":             {"ref": "100–120 steps/min", "normal": 80 <= features["cadence"] <= 140},
        "stride_cv":           {"ref": "< 0.04",            "normal": features["stride_cv"] < 0.04},
        "arm_swing_asymmetry": {"ref": "< 0.20",            "normal": features["arm_swing_asymmetry"] < 0.20},
        "trunk_sway":          {"ref": "< 0.05",            "normal": features["trunk_sway"] < 0.05},
        "step_symmetry":       {"ref": "< 0.10",            "normal": features["step_symmetry"] < 0.10},
        "freeze_index":        {"ref": "< 2.0",             "normal": features["freeze_index"] < 2.0},
    }

    return {
        "label":        label,
        "risk":         round(risk, 4),
        "band":         band,
        "raw_prob":     round(cnn_risk, 4),
        "features":     features,
        "feature_refs": feature_refs,
        "n_frames":     len(frames_data),
        "duration_s":   features["duration_s"],
    }


def _heuristic_risk(features: dict) -> float:
    """Simple weighted heuristic when CNN is unavailable."""
    score = 0.0
    if features["cadence"] < 90:
        score += 0.25
    if features["stride_cv"] > 0.05:
        score += 0.20
    if features["arm_swing_asymmetry"] > 0.30:
        score += 0.25
    if features["freeze_index"] > 3.0:
        score += 0.20
    if features["step_symmetry"] > 0.20:
        score += 0.10
    return min(score, 0.95)


def _adjust_for_demographics(risk: float, demographics: dict) -> float:
    """
    Calibrate risk score using demographic context.
    Age and medication status are the most impactful adjustments.
    """
    if not demographics:
        return risk

    adjusted = risk
    age = demographics.get("age", 0)

    # Age calibration: PD onset almost exclusively after 50
    if age and age < 40:
        adjusted *= 0.7   # significantly reduce false positives in young users
    elif age and age > 70:
        adjusted = min(adjusted * 1.1, 0.99)  # slight increase for older users

    # Medication flag: if on PD meds and score is low, add warning note
    # (score adjustment not needed — handled in display layer)

    return round(float(np.clip(adjusted, 0.0, 1.0)), 4)
