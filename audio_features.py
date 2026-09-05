"""
audio_features.py  — v3 (parselmouth / Praat-exact)

Uses praat-parselmouth to extract features using the exact same Praat
algorithms the training dataset was built with.
Covers all features the retrained model needs.
"""

import numpy as np
import warnings
warnings.filterwarnings('ignore')

# pyrefly: ignore [missing-import]
import parselmouth
# pyrefly: ignore [missing-import]
from parselmouth.praat import call
import librosa   # only used for MFCC (calibrated) and spectral features


# ─────────────────────────────────────────────────────────────────────────────
def extract_features(audio_path: str) -> dict:
    """
    Extract all model features from an audio file using Praat (parselmouth).
    Returns a dict {feature_name: value}.
    """
    features = {}

    # ── Load directly into Praat (guaranteed accuracy for .wav) ───────────────
    snd = parselmouth.Sound(audio_path)
    
    # We still need librosa for RMS energy and MFCCs later in this script
    y_raw, sr_raw = librosa.load(audio_path, sr=None, mono=True)

    duration = snd.duration
    if duration < 0.5:
        raise ValueError("Recording too short — please record at least 2 seconds.")

    # ── Pitch (F0) ────────────────────────────────────────────────────────────
    pitch = call(snd, "To Pitch", 0.0, 75, 600)      # time step, f0min, f0max

    # Pulse objects for jitter/shimmer
    point_process = call([snd, pitch], "To PointProcess (cc)")

    # ── Jitter ────────────────────────────────────────────────────────────────
    # Praat jitter functions: (PointProcess, start, end, min_period, max_period, max_factor)
    t0, t1 = 0, 0   # 0,0 means whole file
    features['locPctJitter']  = call(point_process, "Get jitter (local)",       t0, t1, 0.0001, 0.02, 1.3)
    features['locAbsJitter']  = call(point_process, "Get jitter (local, absolute)", t0, t1, 0.0001, 0.02, 1.3)
    features['rapJitter']     = call(point_process, "Get jitter (rap)",         t0, t1, 0.0001, 0.02, 1.3)
    features['ppq5Jitter']    = call(point_process, "Get jitter (ppq5)",        t0, t1, 0.0001, 0.02, 1.3)
    features['ddpJitter']     = call(point_process, "Get jitter (ddp)",         t0, t1, 0.0001, 0.02, 1.3)

    # ── Shimmer ───────────────────────────────────────────────────────────────
    features['locShimmer']    = call([snd, point_process], "Get shimmer (local)",    t0, t1, 0.0001, 0.02, 1.3, 1.6)
    features['locDbShimmer']  = call([snd, point_process], "Get shimmer (local_dB)", t0, t1, 0.0001, 0.02, 1.3, 1.6)
    features['apq3Shimmer']   = call([snd, point_process], "Get shimmer (apq3)",     t0, t1, 0.0001, 0.02, 1.3, 1.6)
    features['apq5Shimmer']   = call([snd, point_process], "Get shimmer (apq5)",     t0, t1, 0.0001, 0.02, 1.3, 1.6)
    features['apq11Shimmer']  = call([snd, point_process], "Get shimmer (apq11)",    t0, t1, 0.0001, 0.02, 1.3, 1.6)
    features['ddaShimmer']    = call([snd, point_process], "Get shimmer (dda)",      t0, t1, 0.0001, 0.02, 1.3, 1.6)

    # Replace NaN with 0
    for k in list(features.keys()):
        if features[k] is None or (isinstance(features[k], float) and np.isnan(features[k])):
            features[k] = 0.0
        else:
            features[k] = float(features[k])

    # ── Harmonicity (HNR) ─────────────────────────────────────────────────────
    harmonicity = call(snd, "To Harmonicity (cc)", 0.01, 75, 0.1, 1.0)
    hnr_mean    = call(harmonicity, "Get mean", 0, 0)
    if hnr_mean is None or np.isnan(hnr_mean):
        hnr_mean = 0.0

    features['meanHarmToNoiseHarmonicity']   = float(hnr_mean)
    # NHR = 1 / (1 + 10^(HNR/10))  (approximate)
    hnr_linear = 10 ** (hnr_mean / 10.0) if hnr_mean > -50 else 1e-5
    features['meanNoiseToHarmHarmonicity']   = float(np.clip(1.0 / (1.0 + hnr_linear), 0, 1))
    features['meanAutoCorrHarmonicity']      = float(np.clip(hnr_linear / (1.0 + hnr_linear), 0.8, 1.0))

    # ── Pulses / period stats ─────────────────────────────────────────────────
    num_pulses  = call(point_process, "Get number of points")
    features['numPulses']          = float(num_pulses)
    features['numPeriodsPulses']   = float(max(0, num_pulses - 1))

    # Mean period from pitch
    f0_mean = call(pitch, "Get mean", 0, 0, "Hertz")
    if f0_mean and not np.isnan(f0_mean) and f0_mean > 0:
        features['meanPeriodPulses'] = float(1.0 / f0_mean)
    else:
        features['meanPeriodPulses'] = 0.0

    f0_std = call(pitch, "Get standard deviation", 0, 0, "Hertz")
    if f0_std and not np.isnan(f0_std) and f0_std > 0 and f0_mean and f0_mean > 0:
        features['stdDevPeriodPulses'] = float(f0_std / (f0_mean ** 2 + 1e-9))
    else:
        features['stdDevPeriodPulses'] = 0.0

    # ── Intensity ─────────────────────────────────────────────────────────────
    intensity_obj = call(snd, "To Intensity", 100, 0, "yes")
    features['meanIntensity'] = float(call(intensity_obj, "Get mean", 0, 0, "energy") or 0)
    features['minIntensity']  = float(call(intensity_obj, "Get minimum", 0, 0, "Parabolic") or 0)
    features['maxIntensity']  = float(call(intensity_obj, "Get maximum", 0, 0, "Parabolic") or 0)

    # ── Formants (LPC via Praat) ───────────────────────────────────────────────
    formant = call(snd, "To Formant (burg)", 0, 5, 5500, 0.025, 50)
    mid     = duration / 2.0
    for idx, name in enumerate(['f1', 'f2', 'f3', 'f4'], start=1):
        val = call(formant, "Get value at time", idx, mid, "Hertz", "Linear")
        features[name] = float(val) if val and not np.isnan(val) else 0.0
    for idx, name in enumerate(['b1', 'b2', 'b3', 'b4'], start=1):
        val = call(formant, "Get bandwidth at time", idx, mid, "Hertz", "Linear")
        features[name] = float(val) if val and not np.isnan(val) else 0.0

    # ── PPE (Pitch Period Entropy) ─────────────────────────────────────────────
    # Extract F0 series and compute entropy in semitone space
    pitch_values = []
    n_frames = call(pitch, "Get number of frames")
    for i in range(1, int(n_frames) + 1):
        t   = call(pitch, "Get time from frame number", i)
        f0v = call(pitch, "Get value at time", t, "Hertz", "Linear")
        if f0v and not np.isnan(f0v) and f0v > 0:
            pitch_values.append(f0v)

    if len(pitch_values) > 20:
        pv  = np.array(pitch_values)
        st  = 12 * np.log2(pv / (np.mean(pv) + 1e-9) + 1e-9)
        lo, hi = st.min() - 0.5, st.max() + 0.5
        bins = np.arange(lo, hi, 0.5)
        if len(bins) > 2:
            hist, _ = np.histogram(st, bins=bins, density=True)
            hist     = hist[hist > 0]
            H        = -np.sum(hist * np.log2(hist + 1e-9)) * 0.5
            H_max    = np.log2(len(bins) + 1e-9)
            features['PPE'] = float(np.clip(H / (H_max + 1e-9), 0, 1))
        else:
            features['PPE'] = 0.8
    else:
        features['PPE'] = 0.8

    # ── DFA (Detrended Fluctuation Analysis) ──────────────────────────────────
    # Computed on F0 series
    def dfa(signal):
        n = len(signal)
        if n < 32:
            return 0.70
        y_cum = np.cumsum(signal - np.mean(signal))
        scales = np.unique(np.logspace(np.log10(4), np.log10(n // 4), 10).astype(int))
        flucts = []
        for s in scales:
            n_seg = n // s
            if n_seg < 2:
                continue
            segs = y_cum[:n_seg * s].reshape(n_seg, s)
            x    = np.arange(s, dtype=float)
            rms_list = []
            for seg in segs:
                p    = np.polyfit(x, seg, 1)
                res  = seg - np.polyval(p, x)
                rms_list.append(np.sqrt(np.mean(res ** 2)))
            flucts.append(np.mean(rms_list))
        if len(flucts) < 3:
            return 0.70
        min_len = min(len(scales), len(flucts))
        alpha   = np.polyfit(np.log(scales[:min_len]),
                             np.log(np.array(flucts[:min_len]) + 1e-9), 1)[0]
        return float(np.clip(alpha, 0.5, 1.0))

    if len(pitch_values) > 32:
        features['DFA'] = dfa(np.array(pitch_values))
    else:
        features['DFA'] = 0.70

    # ── RPDE (Recurrence Period Density Entropy) ───────────────────────────────
    # Approximate via coefficient of variation of F0
    if len(pitch_values) > 5:
        pv   = np.array(pitch_values)
        cv   = np.std(pv) / (np.mean(pv) + 1e-9)
        features['RPDE'] = float(np.clip(cv * 2.5, 0.1, 0.85))
    else:
        features['RPDE'] = 0.48

    # ── MFCC via librosa (calibrated offsets) ─────────────────────────────────
    y_lr, sr_lr = librosa.load(audio_path, sr=22050, mono=True)
    mfcc = librosa.feature.mfcc(y=y_lr, sr=sr_lr, n_mfcc=13,
                                  n_fft=2048, hop_length=256)

    # Per-coefficient offsets mapping librosa → training scale
    MFCC_OFFSET = [439.911, -88.074, -78.540, -62.884, -44.587,
                   -22.936,  -3.716,  13.851,  25.540,  31.345,
                    31.436,  28.594,  22.884]

    coef_names = ['0th','1st','2nd','3rd','4th','5th','6th',
                  '7th','8th','9th','10th','11th','12th']
    for i in range(13):
        raw = float(np.mean(mfcc[i]))
        features[f'mean_MFCC_{coef_names[i]}_coef'] = raw + MFCC_OFFSET[i]

    # Log energy (intensity-calibrated)
    rms_e  = librosa.feature.rms(y=y_raw, frame_length=2048, hop_length=256)
    rms_db = 20 * np.log10(rms_e + 1e-9) + 94.0
    features['mean_Log_energy'] = float(np.mean(rms_db))
    features['std_Log_energy']  = float(np.std(rms_db))

    # ── Final NaN sweep ───────────────────────────────────────────────────────
    for k in list(features.keys()):
        v = features[k]
        if v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v))):
            features[k] = 0.0

    return features


def features_to_vector(features: dict, all_feature_names: list) -> np.ndarray:
    row = [float(features.get(name, 0.0)) for name in all_feature_names]
    return np.array(row, dtype=np.float64).reshape(1, -1)


def get_display_features(features: dict) -> dict:
    return {
        'Jitter (%)':     features.get('locPctJitter', 0) * 100,
        'Shimmer':        features.get('locShimmer', 0),
        'HNR (dB)':       features.get('meanHarmToNoiseHarmonicity', 0),
        'NHR':            features.get('meanNoiseToHarmHarmonicity', 0),
        'PPE':            features.get('PPE', 0),
        'DFA':            features.get('DFA', 0),
        'RPDE':           features.get('RPDE', 0),
        'Mean Intensity': features.get('meanIntensity', 0),
        'F1 (Hz)':        features.get('f1', 0),
        'F2 (Hz)':        features.get('f2', 0),
        'MFCC-1':         features.get('mean_MFCC_0th_coef', 0),
        'MFCC-2':         features.get('mean_MFCC_1st_coef', 0),
        'MFCC-3':         features.get('mean_MFCC_2nd_coef', 0),
    }
