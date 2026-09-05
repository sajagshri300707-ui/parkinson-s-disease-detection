"""Voice prediction — extracted from app.py, no Streamlit dependency."""
import os, io, tempfile
import numpy as np
import librosa

from .models import sp_art, SPEECH_READY

# Import feature extractors from project root
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from audio_features import extract_features, features_to_vector


def predict_voice(file_bytes: bytes, suffix: str) -> dict:
    """
    Run voice biomarker extraction + classification.
    Returns a dict ready to JSON-serialise.
    """
    if not SPEECH_READY:
        raise RuntimeError("Speech model not loaded. Run retrain_librosa.py first.")

    # Write to temp file so we can convert it
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    import soundfile as sf
    wav_path = tmp_path
    
    try:
        # Universal Converter: Convert ANY format to .wav
        if suffix.lower() != ".wav":
            y, sr = librosa.load(tmp_path, sr=None)
            wav_path = tmp_path + ".wav"
            sf.write(wav_path, y, sr)
            os.unlink(tmp_path) # Delete original non-wav temp file
            
        feats = extract_features(wav_path)
    finally:
        if os.path.exists(wav_path):
            os.unlink(wav_path)

    # Feature vector → scale → select → predict
    vec  = features_to_vector(feats, sp_art["all_features"])
    sc   = sp_art["scaler"].transform(vec)
    sel  = sp_art["selector"].transform(sc)
    prob = sp_art["model"].predict_proba(sel)[0]
    pred = int(sp_art["model"].predict(sel)[0])

    risk   = float(prob[1])
    label  = "parkinson" if pred == 1 else "healthy"

    # Load waveform for visualisation data
    y, sr = librosa.load(io.BytesIO(file_bytes), sr=22050, mono=True)
    duration = float(len(y) / sr)

    # Downsample waveform to 500 points for frontend chart
    step = max(1, len(y) // 500)
    waveform = y[::step].tolist()
    times    = np.linspace(0, duration, len(waveform)).tolist()

    # Mel spectrogram (64 bands, downsampled for JSON)
    S = librosa.power_to_db(
        librosa.feature.melspectrogram(y=y, sr=sr, n_mels=64), ref=np.max
    )
    # Downsample time axis to 100 frames
    step_s = max(1, S.shape[1] // 100)
    spec = S[:, ::step_s].tolist()

    # Key biomarkers for display
    biomarkers = {
        "Jitter (%)":   round(feats.get("locPctJitter", 0) * 100, 4),
        "Shimmer":      round(feats.get("locShimmer", 0), 4),
        "HNR (dB)":     round(feats.get("meanHarmToNoiseHarmonicity", 0), 4),
        "PPE":          round(feats.get("PPE", 0), 4),
        "DFA":          round(feats.get("DFA", 0), 4),
        "RPDE":         round(feats.get("RPDE", 0), 4),
        "NHR":          round(feats.get("meanNoiseToHarmHarmonicity", 0), 4),
        "Intensity":    round(feats.get("meanIntensity", 0), 4),
    }

    biomarker_refs = {
        "Jitter (%)":  "< 1.04",
        "Shimmer":     "< 0.167",
        "HNR (dB)":    "> 20",
        "PPE":         "< 0.18",
        "DFA":         "~0.72",
        "RPDE":        "< 0.5",
        "NHR":         "< 0.03",
        "Intensity":   "70–80 dB",
    }

    return {
        "label":         label,
        "risk":          risk,
        "confidence":    float(prob[pred]),
        "biomarkers":    biomarkers,
        "biomarker_refs": biomarker_refs,
        "waveform":      {"times": times, "values": waveform},
        "spectrogram":   spec,
        "duration_s":    round(duration, 2),
        "sr":            sr,
    }
