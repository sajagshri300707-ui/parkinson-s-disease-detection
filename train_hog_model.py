"""
Train HOG-based image models for spiral and wave hand-drawn drawings.

Uses two datasets:
  1. archive/Dataset/Dataset/  — Large dataset (3264 images, balanced)
     Healthy/ and Parkinson/ folders — used as the MAIN model
  2. archive/spiral/ and archive/wave/ — Original Kaggle split dataset
     Used as secondary models for spiral/wave specific classification

Saves: hog_model.pkl
"""
import os, cv2, pickle, warnings
import numpy as np
from skimage import feature as skfeature
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

BASE = os.path.join(os.path.dirname(__file__), 'archive')

print("=" * 62)
print("  HOG Drawing Model — Large Dataset + Spiral/Wave")
print("=" * 62)

# ── HOG feature extractor ─────────────────────────────────────────────────────
def extract_hog(img_path):
    img = cv2.imread(img_path)
    if img is None: return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (200, 200))
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    return skfeature.hog(
        gray, orientations=9,
        pixels_per_cell=(10, 10), cells_per_block=(2, 2),
        transform_sqrt=True, block_norm="L1"
    )

# ── Load from flat folder structure (Healthy/ Parkinson/) ────────────────────
def load_flat(base_path, max_per_class=None):
    data, labels = [], []
    for label, folder_name in [(0, 'Healthy'), (1, 'Parkinson')]:
        folder = os.path.join(base_path, folder_name)
        files  = [f for f in sorted(os.listdir(folder)) if f.lower().endswith('.png')]
        if max_per_class:
            files = files[:max_per_class]
        for fname in files:
            h = extract_hog(os.path.join(folder, fname))
            if h is not None:
                data.append(h); labels.append(label)
    return np.array(data), np.array(labels)

# ── Load from split structure (training/ testing/ each with healthy/ parkinson/)
def load_split(dtype, split):
    data, labels = [], []
    for label_name, label_val in [('healthy', 0), ('parkinson', 1)]:
        folder = os.path.join(BASE, dtype, split, label_name)
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith(('.png','.jpg','.jpeg')): continue
            h = extract_hog(os.path.join(folder, fname))
            if h is not None:
                data.append(h); labels.append(label_val)
    return np.array(data), np.array(labels)

# ── Train and calibrate ───────────────────────────────────────────────────────
def train_and_calibrate(X_train, y_train, X_test, y_test, name):
    print(f"\n  [{name}]  Train:{len(X_train)}  Test:{len(X_test)}")

    # Random Forest
    rf = RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=42)
    rf.fit(X_train, y_train)
    rf_acc = accuracy_score(y_test, rf.predict(X_test))

    # XGBoost
    xgb = XGBClassifier(n_estimators=300, random_state=42, eval_metric='logloss', verbosity=0)
    xgb.fit(X_train, y_train)
    xgb_acc = accuracy_score(y_test, xgb.predict(X_test))

    best      = rf if rf_acc >= xgb_acc else xgb
    best_acc  = max(rf_acc, xgb_acc)
    best_name = 'Random Forest' if rf_acc >= xgb_acc else 'XGBoost'
    print(f"  RF={rf_acc*100:.1f}%  XGB={xgb_acc*100:.1f}%  → {best_name} ({best_acc*100:.1f}%)")

    # Isotonic calibration via cross-val OOF on training set
    cv5    = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof    = cross_val_predict(best, X_train, y_train, cv=cv5, method='predict_proba')[:, 1]
    iso    = IsotonicRegression(out_of_bounds='clip')
    iso.fit(oof, y_train.astype(float))

    # Verify calibrated scores
    raw_test   = best.predict_proba(X_test)[:, 1]
    cal_test   = iso.predict(raw_test)
    cal_pred   = (cal_test >= 0.5).astype(int)
    cal_acc    = accuracy_score(y_test, cal_pred)
    h_scores   = cal_test[y_test == 0]
    p_scores   = cal_test[y_test == 1]
    print(f"  Calibrated acc: {cal_acc*100:.1f}%")
    print(f"  Healthy  mean: {h_scores.mean()*100:.1f}%  |  Parkinson mean: {p_scores.mean()*100:.1f}%")
    print(classification_report(y_test, cal_pred, target_names=['Healthy', 'Parkinson'], digits=3))

    return {
        'model':      best,
        'iso':        iso,
        'model_name': best_name,
        'p_idx':      1,
        'accuracy':   cal_acc,
        'le':         None,  # not needed — using 0/1 directly
    }

# ── 1. MAIN MODEL — Large dataset (used for all image uploads) ────────────────
print("\n[1/3] Loading large dataset (archive/Dataset/Dataset/)...")
BIG_PATH = os.path.join(BASE, 'Dataset', 'Dataset')
X_big, y_big = load_flat(BIG_PATH)
print(f"  Total: {len(X_big)} images  ({sum(y_big==0)} healthy, {sum(y_big==1)} parkinson)")

X_tr, X_te, y_tr, y_te = train_test_split(X_big, y_big, test_size=0.2,
                                             stratify=y_big, random_state=42)
main_result = train_and_calibrate(X_tr, y_tr, X_te, y_te, "MAIN (large dataset)")

# ── 2. SPIRAL — original Kaggle dataset ───────────────────────────────────────
print("\n[2/3] Training spiral-specific model...")
X_sp_tr, y_sp_tr = load_split('spiral', 'training')
X_sp_te, y_sp_te = load_split('spiral', 'testing')
# Combine with some of the big dataset for better generalization
spiral_result = train_and_calibrate(X_sp_tr, y_sp_tr, X_sp_te, y_sp_te, "SPIRAL")

# ── 3. WAVE — original Kaggle dataset ─────────────────────────────────────────
print("\n[3/3] Training wave-specific model...")
X_wv_tr, y_wv_tr = load_split('wave', 'training')
X_wv_te, y_wv_te = load_split('wave', 'testing')
wave_result = train_and_calibrate(X_wv_tr, y_wv_tr, X_wv_te, y_wv_te, "WAVE")

# ── Save ──────────────────────────────────────────────────────────────────────
hog_artifacts = {
    'main':   main_result,    # used for all general drawing uploads
    'spiral': spiral_result,  # fallback: spiral-specific
    'wave':   wave_result,    # fallback: wave-specific
}
with open('hog_model.pkl', 'wb') as f:
    pickle.dump(hog_artifacts, f)

print(f"\n✅  Saved hog_model.pkl")
print(f"   Main    → {main_result['model_name']} ({main_result['accuracy']*100:.1f}%)  [3264 images]")
print(f"   Spiral  → {spiral_result['model_name']} ({spiral_result['accuracy']*100:.1f}%)")
print(f"   Wave    → {wave_result['model_name']} ({wave_result['accuracy']*100:.1f}%)")
import os, cv2, pickle, warnings
import numpy as np
from skimage import feature as skfeature
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

BASE = os.path.join(os.path.dirname(__file__), 'archive')

print("=" * 58)
print("  HOG Drawing Model — Spiral + Wave")
print("=" * 58)

# ── HOG feature extractor ─────────────────────────────────────────────────────
def extract_hog(img_path):
    img  = cv2.imread(img_path)
    if img is None: return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (200, 200))
    gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    return skfeature.hog(
        gray, orientations=9,
        pixels_per_cell=(10, 10), cells_per_block=(2, 2),
        transform_sqrt=True, block_norm="L1"
    )

# ── Load one split ─────────────────────────────────────────────────────────────
def load_split(dtype, split):
    data, labels = [], []
    for label in ['healthy', 'parkinson']:
        folder = os.path.join(BASE, dtype, split, label)
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith(('.png', '.jpg', '.jpeg')): continue
            h = extract_hog(os.path.join(folder, fname))
            if h is not None:
                data.append(h)
                labels.append(label)
    return np.array(data), np.array(labels)

# ── Train one drawing type ─────────────────────────────────────────────────────
def train_one(dtype):
    print(f"\n  [{dtype.upper()}]")
    X_train, y_train = load_split(dtype, 'training')
    X_test,  y_test  = load_split(dtype, 'testing')
    print(f"  Train: {len(X_train)}  Test: {len(X_test)}")

    le = LabelEncoder()
    y_train_e = le.fit_transform(y_train)   # healthy=0, parkinson=1
    y_test_e  = le.transform(y_test)
    p_idx     = list(le.classes_).index('parkinson')

    # Random Forest
    rf = RandomForestClassifier(n_estimators=200, random_state=42)
    rf.fit(X_train, y_train_e)
    rf_acc = accuracy_score(y_test_e, rf.predict(X_test))

    # XGBoost
    xgb = XGBClassifier(n_estimators=200, random_state=42,
                         eval_metric='logloss', verbosity=0)
    xgb.fit(X_train, y_train_e)
    xgb_acc = accuracy_score(y_test_e, xgb.predict(X_test))

    # Pick best
    best      = rf  if rf_acc >= xgb_acc else xgb
    best_acc  = max(rf_acc, xgb_acc)
    best_name = 'Random Forest' if rf_acc >= xgb_acc else 'XGBoost'
    print(f"  RF={rf_acc*100:.1f}%  XGB={xgb_acc*100:.1f}%  → {best_name} ({best_acc*100:.1f}%)")

    # ── Isotonic calibration via cross-val OOF probabilities ──────────────────
    # Use 5-fold cross-val to get OOF probabilities, fit isotonic mapping
    cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof_probs = cross_val_predict(best, X_train, y_train_e,
                                   cv=cv5, method='predict_proba')[:, p_idx]
    iso = IsotonicRegression(out_of_bounds='clip')
    iso.fit(oof_probs, y_train_e.astype(float))

    # Test calibrated predictions
    raw_test = best.predict_proba(X_test)[:, p_idx]
    cal_test  = iso.predict(raw_test)
    cal_pred  = (cal_test >= 0.5).astype(int)
    cal_acc   = accuracy_score(y_test_e, cal_pred)
    print(f"  Calibrated accuracy: {cal_acc*100:.1f}%")

    # Score separation after calibration
    healthy_scores  = cal_test[y_test_e == 0]
    parkinson_scores = cal_test[y_test_e == 1]
    print(f"  Healthy  mean score: {healthy_scores.mean()*100:.1f}%")
    print(f"  Parkins. mean score: {parkinson_scores.mean()*100:.1f}%")

    print(classification_report(y_test_e, cal_pred,
                                 target_names=le.classes_, digits=3))
    cm = confusion_matrix(y_test_e, cal_pred)
    print(f"  Confusion: TN={cm[0,0]} FP={cm[0,1]} FN={cm[1,0]} TP={cm[1,1]}")

    return {
        'model':      best,
        'iso':        iso,
        'model_name': best_name,
        'le':         le,
        'p_idx':      p_idx,
        'accuracy':   cal_acc,
    }

spiral_result = train_one('spiral')
wave_result   = train_one('wave')

# ── Save ──────────────────────────────────────────────────────────────────────
hog_artifacts = {
    'spiral': spiral_result,
    'wave':   wave_result,
}
with open('hog_model.pkl', 'wb') as f:
    pickle.dump(hog_artifacts, f)

print(f"\n✅  Saved hog_model.pkl (with isotonic calibration)")
print(f"   Spiral → {spiral_result['model_name']} ({spiral_result['accuracy']*100:.1f}%)")
print(f"   Wave   → {wave_result['model_name']}   ({wave_result['accuracy']*100:.1f}%)")
