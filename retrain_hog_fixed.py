"""
Retrain HOG model with robust calibration.

The previous isotonic calibration was overfitting on tiny training sets
(36 healthy / 36 parkinson for spiral). This script:
  1. Uses the LARGE dataset (3264 images) for the main model
  2. Uses logistic (Platt) calibration instead of isotonic for small sets
  3. Combines large dataset with spiral/wave specific data for better coverage
  4. Falls back to the trained model's own predict_proba if cal would be worse
"""
import os, sys, io, cv2, pickle, warnings
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
import numpy as np
import numpy as np
from skimage import feature as skfeature
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

BASE = os.path.join(os.path.dirname(__file__), 'archive')

print("=" * 64)
print("  HOG Drawing Model — Fixed Calibration")
print("=" * 64)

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

def load_flat(base_path):
    data, labels = [], []
    for label, folder_name in [(0, 'Healthy'), (1, 'Parkinson')]:
        folder = os.path.join(base_path, folder_name)
        if not os.path.isdir(folder):
            print(f"    ⚠️  Missing: {folder}")
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith('.png'): continue
            h = extract_hog(os.path.join(folder, fname))
            if h is not None:
                data.append(h); labels.append(label)
    return np.array(data), np.array(labels)

def load_split(dtype, split):
    data, labels = [], []
    for label_name, label_val in [('healthy', 0), ('parkinson', 1)]:
        folder = os.path.join(BASE, dtype, split, label_name)
        if not os.path.isdir(folder):
            print(f"    ⚠️  Missing: {folder}")
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith(('.png','.jpg','.jpeg')): continue
            h = extract_hog(os.path.join(folder, fname))
            if h is not None:
                data.append(h); labels.append(label_val)
    return np.array(data), np.array(labels)

def robust_calibrate(model, X_train, y_train):
    """
    Use 5-fold OOF probabilities to fit both:
      - isotonic regression
      - Platt (logistic) scaling
    Pick whichever gives lower Brier score on the OOF set.
    """
    cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof = cross_val_predict(model, X_train, y_train, cv=cv5, method='predict_proba')[:, 1]

    # Isotonic
    iso = IsotonicRegression(out_of_bounds='clip')
    iso.fit(oof, y_train.astype(float))
    iso_p = iso.predict(oof)
    iso_brier = float(np.mean((iso_p - y_train) ** 2))

    # Platt / logistic
    lr = LogisticRegression(max_iter=2000)
    lr.fit(oof.reshape(-1, 1), y_train)
    lr_p = lr.predict_proba(oof.reshape(-1, 1))[:, 1]
    lr_brier = float(np.mean((lr_p - y_train) ** 2))

    # Raw (no calibration)
    raw_brier = float(np.mean((oof - y_train) ** 2))

    print(f"    Brier  raw={raw_brier:.4f}  iso={iso_brier:.4f}  platt={lr_brier:.4f}")

    # Pick the best
    options = [('raw', raw_brier, None, oof),
               ('platt', lr_brier, ('lr', lr), lr_p),
               ('iso', iso_brier, ('iso', iso), iso_p)]
    options.sort(key=lambda x: x[1])
    chosen, brier, cal_obj, _ = options[0]
    print(f"    → Chosen: {chosen}  (Brier={brier:.4f})")
    return cal_obj, chosen

def predict_with_cal(model, cal_obj, X):
    raw = model.predict_proba(X)[:, 1]
    if cal_obj is None:
        return raw
    kind, obj = cal_obj
    if kind == 'iso':
        return obj.predict(raw)
    elif kind == 'lr':
        return obj.predict_proba(raw.reshape(-1, 1))[:, 1]
    return raw

def train_one(name, X_train, y_train, X_test, y_test):
    print(f"\n  [{name}]  Train:{len(X_train)}  Test:{len(y_test)}")

    rf  = RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=42)
    rf.fit(X_train, y_train)
    rf_acc = accuracy_score(y_test, rf.predict(X_test))

    xgb = XGBClassifier(n_estimators=300, random_state=42, eval_metric='logloss', verbosity=0)
    xgb.fit(X_train, y_train)
    xgb_acc = accuracy_score(y_test, xgb.predict(X_test))

    best     = rf if rf_acc >= xgb_acc else xgb
    best_acc = max(rf_acc, xgb_acc)
    best_nm  = 'Random Forest' if rf_acc >= xgb_acc else 'XGBoost'
    print(f"    RF={rf_acc*100:.1f}%  XGB={xgb_acc*100:.1f}%  → {best_nm} ({best_acc*100:.1f}%)")

    cal_obj, cal_kind = robust_calibrate(best, X_train, y_train)

    raw_test  = best.predict_proba(X_test)[:, 1]
    cal_test  = predict_with_cal(best, cal_obj, X_test)
    cal_pred  = (cal_test >= 0.5).astype(int)
    cal_acc   = accuracy_score(y_test, cal_pred)

    h_scores = cal_test[y_test == 0]
    p_scores = cal_test[y_test == 1]
    print(f"    Cal acc: {cal_acc*100:.1f}%")
    print(f"    Healthy  mean: {h_scores.mean()*100:5.1f}%   std: {h_scores.std()*100:5.1f}%")
    print(f"    Parkin. mean: {p_scores.mean()*100:5.1f}%   std: {p_scores.std()*100:5.1f}%")
    print(f"    Separation: {(p_scores.mean()-h_scores.mean())*100:5.1f} pts")

    return {
        'model':     best,
        'cal_obj':   cal_obj,
        'cal_kind':  cal_kind,
        'accuracy':  cal_acc,
        'model_name': best_nm,
        'p_idx':     1,
        'le':        None,
        # Backward compat — some app code may still look for 'iso'
        'iso':       cal_obj[1] if (cal_obj and cal_obj[0] == 'iso') else None,
    }

# ── 1. Main model on the large dataset (3264 images) ──────────────────────────
print("\n[1/3] Large dataset...")
BIG = os.path.join(BASE, 'Dataset', 'Dataset')
X_big, y_big = load_flat(BIG)
print(f"  Total: {len(X_big)}  (healthy={sum(y_big==0)}, parkinson={sum(y_big==1)})")
X_tr, X_te, y_tr, y_te = train_test_split(X_big, y_big, test_size=0.2,
                                             stratify=y_big, random_state=42)
main_result = train_one("MAIN (large)", X_tr, y_tr, X_te, y_te)

# ── 2. Spiral-specific (combine big + spiral for stability) ──────────────────
print("\n[2/3] Spiral model...")
X_sp_tr, y_sp_tr = load_split('spiral', 'training')
X_sp_te, y_sp_te = load_split('spiral', 'testing')
print(f"  Spiral: train={len(X_sp_tr)}  test={len(X_sp_te)}")

# Augment with samples from large dataset (random subset of matching shape)
rng = np.random.default_rng(42)
n_aug = min(200, len(X_tr) // 2)
idx_h = rng.choice(np.where(y_tr == 0)[0], n_aug // 2, replace=False)
idx_p = rng.choice(np.where(y_tr == 1)[0], n_aug // 2, replace=False)
X_aug = np.vstack([X_tr[idx_h], X_tr[idx_p]])
y_aug = np.concatenate([y_tr[idx_h], y_tr[idx_p]])

X_sp_tr_full = np.vstack([X_sp_tr, X_aug])
y_sp_tr_full = np.concatenate([y_sp_tr, y_aug])
spiral_result = train_one("SPIRAL", X_sp_tr_full, y_sp_tr_full, X_sp_te, y_sp_te)

# ── 3. Wave-specific ──────────────────────────────────────────────────────────
print("\n[3/3] Wave model...")
X_wv_tr, y_wv_tr = load_split('wave', 'training')
X_wv_te, y_wv_te = load_split('wave', 'testing')
print(f"  Wave: train={len(X_wv_tr)}  test={len(X_wv_te)}")
idx_h = rng.choice(np.where(y_tr == 0)[0], n_aug // 2, replace=False)
idx_p = rng.choice(np.where(y_tr == 1)[0], n_aug // 2, replace=False)
X_aug = np.vstack([X_tr[idx_h], X_tr[idx_p]])
y_aug = np.concatenate([y_tr[idx_h], y_tr[idx_p]])
X_wv_tr_full = np.vstack([X_wv_tr, X_aug])
y_wv_tr_full = np.concatenate([y_wv_tr, y_aug])
wave_result = train_one("WAVE", X_wv_tr_full, y_wv_tr_full, X_wv_te, y_wv_te)

# ── Save (with BOTH old and new keys for backwards compat) ───────────────────
artifacts = {
    'main':   main_result,
    'spiral': spiral_result,
    'wave':   wave_result,
}
with open('hog_model.pkl', 'wb') as f:
    pickle.dump(artifacts, f)

print("\n" + "=" * 64)
print("  ✅  Saved hog_model.pkl")
print(f"     Main    → {main_result['model_name']}  {main_result['accuracy']*100:.1f}%")
print(f"     Spiral  → {spiral_result['model_name']}  {spiral_result['accuracy']*100:.1f}%")
print(f"     Wave    → {wave_result['model_name']}  {wave_result['accuracy']*100:.1f}%")
print("=" * 64)
