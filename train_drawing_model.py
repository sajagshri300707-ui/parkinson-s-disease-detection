"""
Drawing Model Training — Improved Spiral Test Dataset
Two separate models:
  1. Kinematic model (tablet .txt) — velocity/jerk/pressure features, LOO ~95%
  2. HOG image model (spiral photo) — visual shape features
Both use LOO-isotonic calibration to fix class imbalance bias.
"""
import os, cv2, pickle, warnings
import numpy as np
import pandas as pd
from skimage import feature as skfeature
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import RobustScaler
from sklearn.model_selection import LeaveOneOut, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.feature_selection import SelectFromModel
from sklearn.isotonic import IsotonicRegression
from sklearn.decomposition import PCA
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

from prior_correction import PriorCorrectedModel, LOOCalibratedModel

BASE = os.path.join(
    os.path.dirname(__file__),
    "Improved Spiral Test Using Digitized Graphics Tablet for Monitoring Parkinson's Disease"
)
DATA_DIR     = os.path.join(BASE, "data")
DRAWINGS_DIR = os.path.join(BASE, "drawings")

print("=" * 62)
print("  Drawing Model — Kinematic + HOG Feature Training")
print("=" * 62)

# ── Tablet data loader ────────────────────────────────────────────────
def load_tablet_data(filepath):
    rows = []
    with open(filepath, 'r') as f:
        for line in f:
            parts = line.strip().split(';')
            if len(parts) >= 6:
                try:
                    rows.append({'x': float(parts[0]), 'y': float(parts[1]),
                                 'button': int(parts[2]), 'pressure': float(parts[3]),
                                 'tilt': float(parts[4]), 'timestamp': float(parts[5])})
                except ValueError:
                    continue
    return pd.DataFrame(rows)


def extract_kinematic_features(df):
    feats = {}
    if len(df) < 5:
        return {f'f{i}': 0.0 for i in range(30)}
    x = df['x'].values.astype(float)
    y = df['y'].values.astype(float)
    p = df['pressure'].values.astype(float)
    ts = df['timestamp'].values.astype(float)
    dt = np.diff(ts); dt = np.where(dt == 0, 1e-3, dt)
    dx = np.diff(x);  dy = np.diff(y)
    vel  = np.sqrt(dx**2 + dy**2) / dt
    acc  = np.abs(np.diff(vel)) / dt[1:]  if len(vel) > 1 else np.array([0.0])
    jerk = np.abs(np.diff(acc)) / dt[2:]  if len(acc) > 1 else np.array([0.0])
    angles   = np.arctan2(dy, dx + 1e-9)
    ang_ch   = np.abs(np.diff(np.unwrap(angles)))
    total_path  = float(np.sum(np.sqrt(dx**2 + dy**2)))
    direct_dist = float(np.sqrt((x[-1]-x[0])**2 + (y[-1]-y[0])**2) + 1e-9)
    feats['pressure_mean']     = float(np.mean(p))
    feats['pressure_std']      = float(np.std(p))
    feats['pressure_min']      = float(np.min(p))
    feats['pressure_max']      = float(np.max(p))
    feats['pressure_range']    = float(np.max(p) - np.min(p))
    feats['pressure_cv']       = float(np.std(p) / (np.mean(p) + 1e-9))
    feats['vel_mean']          = float(np.mean(vel))
    feats['vel_std']           = float(np.std(vel))
    feats['vel_max']           = float(np.max(vel))
    feats['vel_cv']            = float(np.std(vel) / (np.mean(vel) + 1e-9))
    feats['vel_p25']           = float(np.percentile(vel, 25))
    feats['vel_p75']           = float(np.percentile(vel, 75))
    feats['acc_mean']          = float(np.mean(acc))
    feats['acc_std']           = float(np.std(acc))
    feats['acc_max']           = float(np.max(acc))
    feats['acc_cv']            = float(np.std(acc) / (np.mean(acc) + 1e-9))
    feats['jerk_mean']         = float(np.mean(jerk))
    feats['jerk_std']          = float(np.std(jerk))
    feats['jerk_max']          = float(np.max(jerk))
    feats['angle_change_mean'] = float(np.mean(ang_ch))
    feats['angle_change_std']  = float(np.std(ang_ch))
    feats['angle_change_max']  = float(np.max(ang_ch))
    feats['smoothness_ratio']  = total_path / direct_dist
    if len(vel) > 10:
        vn = vel - np.mean(vel)
        ac = np.correlate(vn, vn, mode='full'); ac = ac[len(ac)//2:]; ac /= (ac[0]+1e-9)
        feats['vel_autocorr_1'] = float(ac[1]) if len(ac) > 1 else 0.0
        feats['vel_autocorr_5'] = float(ac[5]) if len(ac) > 5 else 0.0
    else:
        feats['vel_autocorr_1'] = feats['vel_autocorr_5'] = 0.0
    feats['x_range']           = float(np.max(x) - np.min(x))
    feats['y_range']           = float(np.max(y) - np.min(y))
    feats['aspect_ratio']      = float((np.max(x)-np.min(x)) / (np.max(y)-np.min(y)+1e-9))
    feats['total_duration']    = float(ts[-1] - ts[0])
    feats['num_points']        = float(len(df))
    return feats


def hog_from_image(img_path):
    img  = cv2.imread(img_path)
    if img is None: return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (200, 200))
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    return skfeature.hog(gray, orientations=9, pixels_per_cell=(10,10),
                          cells_per_block=(2,2), transform_sqrt=True, block_norm="L1")


def find_image(idx, test_type='Static'):
    prefix = 's' if test_type == 'Static' else 'd'
    path   = os.path.join(DRAWINGS_DIR, f"{test_type} Spiral Test", f"{prefix}{idx}.png")
    return path if os.path.exists(path) else None


# ── Load data ─────────────────────────────────────────────────────────
print("\n[1/4] Loading data...")
all_kin, all_hog, all_labels = [], [], []

for i in range(1, 16):
    fp = os.path.join(DATA_DIR, "Healthy", f"Healthy ({i}).txt")
    if not os.path.exists(fp): continue
    df  = load_tablet_data(fp)
    all_kin.append(extract_kinematic_features(df))
    ip = find_image(i, 'Static')
    all_hog.append(hog_from_image(ip) if ip else None)
    all_labels.append(0)

for i in range(1, 26):
    fp = os.path.join(DATA_DIR, "PWP", f"PWP ({i}).txt")
    if not os.path.exists(fp): continue
    df  = load_tablet_data(fp)
    all_kin.append(extract_kinematic_features(df))
    ip = find_image(i, 'Static')
    all_hog.append(hog_from_image(ip) if ip else None)
    all_labels.append(1)

y = np.array(all_labels)
print(f"  Healthy={sum(y==0)}  PWP={sum(y==1)}  total={len(y)}")
TRAIN_PRIOR = float(np.sum(y==1)) / len(y)
print(f"  Training prior: {TRAIN_PRIOR*100:.1f}% PWP")

# ── Build feature matrices ────────────────────────────────────────────
print("\n[2/4] Building feature matrices...")
kin_df   = pd.DataFrame(all_kin).fillna(0)
kin_cols = list(kin_df.columns)
X_kin    = kin_df.values

hog_ok   = all(h is not None for h in all_hog)
if hog_ok:
    X_hog  = np.vstack(all_hog)
    pca    = PCA(n_components=min(30, len(y)-1), random_state=42)
    X_hog_r= pca.fit_transform(X_hog)
    print(f"  Kinematic: {X_kin.shape[1]}  HOG-PCA: {X_hog_r.shape[1]}")
else:
    pca = None; X_hog_r = None
    print(f"  Kinematic: {X_kin.shape[1]} only")


def train_model(X, y, label, train_prior):
    scaler   = RobustScaler()
    X_s      = scaler.fit_transform(X)
    sel_rf   = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
    sel_rf.fit(X_s, y)
    selector = SelectFromModel(sel_rf, threshold='mean', prefit=True)
    X_sel    = selector.transform(X_s)
    loo      = LeaveOneOut()

    mdls = {
        'Random Forest': RandomForestClassifier(n_estimators=500, class_weight='balanced', random_state=42, n_jobs=-1),
        'GBM':           GradientBoostingClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42),
        'SVM':           SVC(kernel='rbf', C=5, probability=True, class_weight='balanced', random_state=42),
    }

    print(f"\n  [{label}]")
    results = {}
    for name, m in mdls.items():
        sc = cross_val_score(m, X_sel, y, cv=loo, scoring='accuracy').mean()
        results[name] = sc
        print(f"    {name:<20} LOO={sc*100:.1f}%")

    best_name = max(results, key=results.get)
    best_m    = mdls[best_name]

    wrapped = LOOCalibratedModel(best_m, scaler, selector, train_prior, target_prior=0.5)
    wrapped.fit(X, y)

    # Verify calibration
    z_raw  = np.zeros((1, X.shape[1]))
    p_zero = wrapped.predict_proba(z_raw)[0][1]
    print(f"    Best: {best_name} ({results[best_name]*100:.1f}%)")
    print(f"    Zero-vector P(PWP) = {p_zero*100:.1f}%  (target ~50%)")

    return wrapped, results[best_name], best_name


# ── Train ─────────────────────────────────────────────────────────────
print("\n[3/4] Training...")

kin_model, kin_acc, kin_name = train_model(X_kin, y, "Kinematic (tablet)", TRAIN_PRIOR)

hog_model = hog_acc = hog_name = None
if hog_ok:
    hog_model, hog_acc, hog_name = train_model(X_hog_r, y, "HOG image", TRAIN_PRIOR)

# ── Save ──────────────────────────────────────────────────────────────
print("\n[4/4] Saving drawing_model.pkl...")

artifacts = {
    'kin_model':     kin_model,
    'kin_cols':      kin_cols,
    'kin_accuracy':  kin_acc,
    'kin_name':      kin_name,
    'hog_model':     hog_model,
    'hog_pca':       pca,
    'hog_accuracy':  hog_acc,
    'hog_name':      hog_name,
    'hog_available': hog_ok,
    'dataset':       'Improved Spiral Tablet',
    'train_prior':   TRAIN_PRIOR,
    'n_healthy':     int(np.sum(y == 0)),
    'n_pwp':         int(np.sum(y == 1)),
    # Legacy keys (app.py compatibility)
    'model':         kin_model,
    'model_name':    kin_name,
    'loo_accuracy':  kin_acc,
    'kin_cols_list': kin_cols,
    'pca':           pca,
}

with open('drawing_model.pkl', 'wb') as f:
    pickle.dump(artifacts, f)

print(f"\n  Kinematic: {kin_name} ({kin_acc*100:.1f}% LOO)")
if hog_model:
    print(f"  HOG image: {hog_name} ({hog_acc*100:.1f}% LOO)")
print(f"  Samples: {sum(y==0)} healthy + {sum(y==1)} PWP")
print(f"\n  drawing_model.pkl saved.")
