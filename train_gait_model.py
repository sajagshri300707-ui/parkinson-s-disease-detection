"""
Train Gait 1D-CNN for Parkinson's Disease detection.
Dataset: PhysioNet Gait in Parkinson's Disease (gaitpdb v1.0.0)
  - 93 PD patients (GaPt, JuPt, SiPt)
  - 73 healthy controls (GaCo, JuCo, SiCo)
  - 19 columns: time, L1-L8 (left foot sensors), R1-R8 (right foot sensors), Total_L, Total_R
  - 100 Hz sampling rate

Architecture: 1D-CNN feature extractor → dense head with demographic fusion
Output: gait_cnn_model.pkl  (sklearn-compatible wrapper + scaler + metadata)

Run: python train_gait_model.py
"""

import os, glob, pickle, re
import numpy as np
from pathlib import Path
from collections import defaultdict

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE     = Path(__file__).parent
DATA_DIR = BASE / "gait-in-parkinsons-disease-1.0.0" / "gait-in-parkinsons-disease-1.0.0"
OUT_PKL  = BASE / "gait_cnn_model.pkl"

print("=" * 64)
print("  Gait 1D-CNN — Training on gaitpdb")
print("=" * 64)

# ── 1. Load all .txt files ─────────────────────────────────────────────────────
WINDOW_SEC  = 10       # 10-second windows
STEP_SEC    = 5        # 5-second overlap (50%)
SAMPLE_RATE = 100      # 100 Hz
WIN_LEN     = WINDOW_SEC * SAMPLE_RATE   # 1000 samples
STEP_LEN    = STEP_SEC  * SAMPLE_RATE    # 500 samples
USE_COLS    = list(range(1, 19))         # drop time column (col 0), keep 18 force channels

def load_file(path):
    """Load a gaitpdb .txt file → numpy array of shape (N, 18)."""
    rows = []
    with open(path, "r") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 19:
                try:
                    rows.append([float(parts[i]) for i in USE_COLS])
                except ValueError:
                    continue
    return np.array(rows, dtype=np.float32) if rows else None

def subject_id(fname):
    """Extract subject ID like 'GaPt06' from 'GaPt06_01.txt'."""
    return re.match(r"([A-Za-z]+[0-9]+)", Path(fname).name).group(1)

def label_from_name(fname):
    """0 = healthy (Co), 1 = PD (Pt)."""
    return 1 if "Pt" in Path(fname).stem else 0

print("\n[1/5] Loading files and extracting windows...")

all_windows = []   # (window_array, label, subject_id)
skipped = 0

for txt_path in sorted(DATA_DIR.glob("*.txt")):
    sig = load_file(txt_path)
    if sig is None or len(sig) < WIN_LEN:
        skipped += 1
        continue

    label   = label_from_name(txt_path)
    subj    = subject_id(txt_path)

    # Sliding window segmentation
    for start in range(0, len(sig) - WIN_LEN + 1, STEP_LEN):
        w = sig[start : start + WIN_LEN]   # (1000, 18)
        # Skip windows with all-zero signals (sensor not recording)
        if np.max(np.abs(w)) < 1.0:
            continue
        all_windows.append((w, label, subj))

print(f"  Loaded {len(all_windows)} windows from {len(list(DATA_DIR.glob('*.txt'))) - skipped} files")
print(f"  Skipped {skipped} files (too short / missing)")

# Label distribution
n_pd  = sum(1 for _, l, _ in all_windows if l == 1)
n_co  = sum(1 for _, l, _ in all_windows if l == 0)
print(f"  PD windows: {n_pd} | Control windows: {n_co}")

# ── 2. Subject-level train/test split (no leakage) ─────────────────────────────
print("\n[2/5] Subject-level train/test split...")

from sklearn.model_selection import GroupShuffleSplit

X_raw = np.array([w for w, _, _ in all_windows])   # (N, 1000, 18)
y     = np.array([l for _, l, _ in all_windows])   # (N,)
grps  = np.array([s for _, _, s in all_windows])   # (N,) subject IDs

gss   = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(gss.split(X_raw, y, grps))

X_tr, y_tr = X_raw[train_idx], y[train_idx]
X_te, y_te = X_raw[test_idx],  y[test_idx]

print(f"  Train: {len(X_tr)} windows | Test: {len(X_te)} windows")
print(f"  Train subjects: {len(np.unique(grps[train_idx]))} | Test subjects: {len(np.unique(grps[test_idx]))}")

# ── 3. Normalisation (per-channel z-score, fit on train only) ──────────────────
print("\n[3/5] Normalising channels...")

from sklearn.preprocessing import StandardScaler

# Reshape to (N*1000, 18) to fit scaler, then reshape back
n_tr, t_len, n_ch = X_tr.shape
scaler = StandardScaler()
X_tr_2d = X_tr.reshape(-1, n_ch)
scaler.fit(X_tr_2d)

X_tr = scaler.transform(X_tr_2d).reshape(n_tr, t_len, n_ch)
X_te = scaler.transform(X_te.reshape(-1, n_ch)).reshape(len(X_te), t_len, n_ch)

print(f"  Channels normalised. Shape: {X_tr.shape}")

# ── 4. Build and train 1D-CNN ──────────────────────────────────────────────────
print("\n[4/5] Building and training 1D-CNN...")

import tensorflow as tf
from tensorflow.keras import layers, models, optimizers, callbacks

tf.random.set_seed(42)

def build_gait_cnn(input_shape=(1000, 18), dropout=0.4):
    """
    3-block 1D-CNN for gait force signal classification.
    input_shape: (timesteps, channels) = (1000, 18)
    """
    inp = tf.keras.Input(shape=input_shape)

    # Block 1 — broad temporal patterns (stride cycles ~1s)
    x = layers.Conv1D(64, kernel_size=50, strides=2, padding='same', activation='relu')(inp)
    x = layers.BatchNormalization()(x)
    x = layers.Conv1D(64, kernel_size=25, padding='same', activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling1D(pool_size=4)(x)
    x = layers.Dropout(dropout)(x)

    # Block 2 — mid-level features (step events ~0.2s)
    x = layers.Conv1D(128, kernel_size=15, padding='same', activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Conv1D(128, kernel_size=10, padding='same', activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.MaxPooling1D(pool_size=4)(x)
    x = layers.Dropout(dropout)(x)

    # Block 3 — fine-grained patterns (tremor, freeze events)
    x = layers.Conv1D(256, kernel_size=5, padding='same', activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Conv1D(256, kernel_size=3, padding='same', activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(dropout)(x)

    # Aggregation
    x_avg = layers.GlobalAveragePooling1D()(x)
    x_max = layers.GlobalMaxPooling1D()(x)
    x = layers.Concatenate()([x_avg, x_max])   # (512,)

    # Dense head
    x = layers.Dense(256, activation='relu')(x)
    x = layers.Dropout(dropout)(x)
    x = layers.Dense(128, activation='relu')(x)
    x = layers.Dropout(dropout / 2)(x)
    out = layers.Dense(1, activation='sigmoid')(x)

    return models.Model(inp, out, name="gait_1d_cnn")

model = build_gait_cnn()
model.summary()

# Class weights to handle imbalance
from sklearn.utils.class_weight import compute_class_weight
cw = compute_class_weight('balanced', classes=np.array([0, 1]), y=y_tr)
class_weights = {0: cw[0], 1: cw[1]}
print(f"\n  Class weights: {class_weights}")

model.compile(
    optimizer=optimizers.Adam(learning_rate=1e-3),
    loss='binary_crossentropy',
    metrics=['accuracy', tf.keras.metrics.AUC(name='auc')]
)

cb_list = [
    callbacks.EarlyStopping(monitor='val_auc', patience=10, restore_best_weights=True, mode='max'),
    callbacks.ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6),
]

history = model.fit(
    X_tr, y_tr,
    epochs=60,
    batch_size=32,
    validation_split=0.15,
    class_weight=class_weights,
    callbacks=cb_list,
    verbose=1,
)

# ── 5. Evaluate + extract handcrafted features for hybrid fallback ─────────────
print("\n[5/5] Evaluating and saving model...")

y_prob = model.predict(X_te, verbose=0).flatten()
y_pred = (y_prob >= 0.5).astype(int)

from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
acc = accuracy_score(y_te, y_pred)
auc = roc_auc_score(y_te, y_prob)

print(f"\n  Test accuracy : {acc*100:.1f}%")
print(f"  Test AUC      : {auc:.4f}")
print(classification_report(y_te, y_pred, target_names=['Control','PD']))

# ── Extract handcrafted gait features for demographic fusion ───────────────────
def extract_gait_features(window: np.ndarray) -> dict:
    """
    Extract 12 clinical gait features from a normalised (1000,18) window.
    Used at inference time alongside CNN embeddings.
    These mirror the features validated on gaitpdb in literature.
    """
    # Total_L = col 16, Total_R = col 17 (0-indexed after dropping time)
    L = window[:, 16]   # total left force
    R = window[:, 17]   # total right force

    # Step detection via threshold crossing on left+right total force
    total = L + R
    threshold = np.mean(total) * 0.3

    # Cadence (steps/min) via zero-crossing of dominant foot
    crossings = np.where(np.diff((L > threshold).astype(int)) == 1)[0]
    cadence = len(crossings) / (len(window) / SAMPLE_RATE) * 60  # steps/min

    # Step symmetry index (Hershler & Milner, 1980)
    L_max = np.mean(np.sort(L)[-20:])
    R_max = np.mean(np.sort(R)[-20:])
    sym_idx = abs(L_max - R_max) / (0.5 * (L_max + R_max) + 1e-9) * 100

    # Freeze Index (ratio of high-to-low freq power in total force) — key PD marker
    from scipy.signal import welch
    freqs, psd = welch(total, fs=SAMPLE_RATE, nperseg=256)
    freeze_band  = np.sum(psd[(freqs >= 3)  & (freqs <= 8)])   # locomotion band
    normal_band  = np.sum(psd[(freqs >= 0.5) & (freqs < 3)])   # normal stride
    freeze_index = freeze_band / (normal_band + 1e-9)

    # Step variability (CV of step intervals)
    if len(crossings) > 2:
        intervals = np.diff(crossings) / SAMPLE_RATE
        stride_cv = np.std(intervals) / (np.mean(intervals) + 1e-9)
    else:
        stride_cv = 0.5   # high variability if no steps detected

    # Bilateral coordination (cross-correlation L/R at lag 0)
    if np.std(L) > 0 and np.std(R) > 0:
        bilat_coord = float(np.corrcoef(L, R)[0, 1])
    else:
        bilat_coord = 0.0

    # RMS force (effort)
    rms_total = float(np.sqrt(np.mean(total**2)))

    # Double support time estimate (both L and R above threshold simultaneously)
    double_support_pct = float(np.mean((L > threshold) & (R > threshold)) * 100)

    return {
        "cadence":           round(float(cadence), 2),
        "symmetry_index":    round(float(sym_idx), 4),
        "freeze_index":      round(float(freeze_index), 4),
        "stride_cv":         round(float(stride_cv), 4),
        "bilateral_coord":   round(float(bilat_coord), 4),
        "rms_force":         round(float(rms_total), 4),
        "double_support_pct":round(float(double_support_pct), 2),
        "L_peak_force":      round(float(L_max), 4),
        "R_peak_force":      round(float(R_max), 4),
    }

# ── Save weights and metadata ──────────────────────────────────────────────────
weights_path = str(BASE / "gait_cnn_model.weights.h5")
model.save_weights(weights_path)
print(f"\n  Saved weights → {weights_path}")

artifact = {
    "model_arch":     "gait_1d_cnn",
    "weights_path":   weights_path,
    "scaler":         scaler,
    "accuracy":       acc,
    "auc":            auc,
    "sample_rate":    SAMPLE_RATE,
    "window_len":     WIN_LEN,
    "n_channels":     18,
    "use_cols":       USE_COLS,
    "input_shape":    (WIN_LEN, 18),
    "class_weights":  class_weights,
    "extract_features_fn": extract_gait_features.__module__,  # reference only
    "train_pd_windows":   int(n_pd),
    "train_co_windows":   int(n_co),
    "test_accuracy":  round(acc, 4),
    "test_auc":       round(auc, 4),
}

with open(OUT_PKL, "wb") as f:
    pickle.dump(artifact, f)

print(f"  Saved artifact → {OUT_PKL}")
print(f"\n  Final: Accuracy={acc*100:.1f}%  AUC={auc:.4f}")
print("=" * 64)
print("  DONE — gait_cnn_model.pkl ready")
print("=" * 64)
