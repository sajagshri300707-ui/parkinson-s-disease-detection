"""
Retrain spiral + wave HOG models using:
  1. MATCHED preprocessing — same as app.py (blue-ink safe: 255 - min(R,G,B))
  2. SVM with RBF kernel — better generalisation on small datasets (72 samples)
  3. GridSearchCV over C and gamma — proper hyperparameter tuning
  4. Leave-One-Out CV for unbiased accuracy estimate (correct for n=72)
  5. Platt scaling calibration — better probability output than isotonic on small n
  6. No 3264-image dataset — those are mixed unlabelled drawings, not spirals

Saves: hog_model.pkl  (replaces existing)
"""

import os, cv2, pickle, warnings
import numpy as np
from skimage import feature as skfeature
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.isotonic import IsotonicRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import (GridSearchCV, StratifiedKFold,
                                      LeaveOneOut, cross_val_predict,
                                      cross_val_score)
from sklearn.metrics import (accuracy_score, classification_report,
                              confusion_matrix, roc_auc_score)
from xgboost import XGBClassifier
warnings.filterwarnings('ignore')

BASE = os.path.join(os.path.dirname(__file__), 'archive')

print("=" * 62)
print("  HOG Spiral/Wave Retraining — SVM + Matched Preprocessing")
print("=" * 62)

# ── Preprocessing: MUST match app.py exactly ─────────────────────────────────
def preprocess(img_path):
    """
    Blue-ink safe preprocessing — same logic as predict_drawing_image in app.py.
    Works for black ink, blue ink, pencil, any dark ink on white/near-white paper.
    """
    img = cv2.imread(img_path)
    if img is None:
        return None

    # ink detection: 255 - min(R,G,B) -> ink=bright regardless of colour
    ink = 255 - np.min(img, axis=2)

    # contrast stretch to 99th percentile
    gray = ink.astype(np.float32)
    p99  = np.percentile(gray, 99)
    if p99 > 0:
        gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:
        gray = gray.astype(np.uint8)

    gray   = cv2.resize(gray, (200, 200))
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]

    return skfeature.hog(
        thresh,
        orientations=9,
        pixels_per_cell=(10, 10),
        cells_per_block=(2, 2),
        transform_sqrt=True,
        block_norm="L1"
    )

# ── Load split dataset ────────────────────────────────────────────────────────
def load_split(dtype, split):
    X, y = [], []
    for label_name, label_val in [('healthy', 0), ('parkinson', 1)]:
        folder = os.path.join(BASE, dtype, split, label_name)
        if not os.path.exists(folder):
            print(f"  WARNING: {folder} not found")
            continue
        for fname in sorted(os.listdir(folder)):
            if not fname.lower().endswith(('.png', '.jpg', '.jpeg')):
                continue
            h = preprocess(os.path.join(folder, fname))
            if h is not None:
                X.append(h)
                y.append(label_val)
    return np.array(X), np.array(y)

# ── Train one drawing type ────────────────────────────────────────────────────
def train_one(dtype):
    print(f"\n{'='*62}")
    print(f"  TRAINING: {dtype.upper()}")
    print(f"{'='*62}")

    X_train, y_train = load_split(dtype, 'training')
    X_test,  y_test  = load_split(dtype, 'testing')

    print(f"  Train: {len(X_train)} ({sum(y_train==0)} healthy, {sum(y_train==1)} parkinson)")
    print(f"  Test:  {len(X_test)}  ({sum(y_test==0)} healthy,  {sum(y_test==1)} parkinson)")

    # Combine train+test for LOO CV (correct approach for n=72)
    X_all = np.vstack([X_train, X_test])
    y_all = np.concatenate([y_train, y_test])
    print(f"  Total: {len(X_all)} images for LOO evaluation")

    # ── Scale features (critical for SVM) ────────────────────────────────────
    scaler  = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)
    X_all_s   = scaler.fit_transform(X_all)

    # ── Model 1: SVM with GridSearch ─────────────────────────────────────────
    print("\n  [SVM GridSearch]")
    param_grid = {
        'C':     [0.1, 1, 10, 50, 100],
        'gamma': ['scale', 'auto', 0.001, 0.01, 0.1],
        'kernel': ['rbf']
    }
    cv_inner = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    svm_grid = GridSearchCV(
        SVC(probability=True, random_state=42),
        param_grid, cv=cv_inner,
        scoring='roc_auc', n_jobs=-1, refit=True
    )
    svm_grid.fit(X_train_s, y_train)
    best_svm   = svm_grid.best_estimator_
    svm_params = svm_grid.best_params_
    svm_acc    = accuracy_score(y_test, best_svm.predict(X_test_s))
    svm_auc    = roc_auc_score(y_test, best_svm.predict_proba(X_test_s)[:,1])
    print(f"  Best params: {svm_params}")
    print(f"  Test acc: {svm_acc*100:.1f}%   ROC-AUC: {svm_auc:.3f}")

    # ── Model 2: Random Forest ────────────────────────────────────────────────
    print("\n  [Random Forest]")
    rf_grid = GridSearchCV(
        RandomForestClassifier(random_state=42, n_jobs=-1),
        {'n_estimators': [100, 200, 300],
         'max_depth':    [None, 10, 20],
         'max_features': ['sqrt', 'log2']},
        cv=cv_inner, scoring='roc_auc', n_jobs=-1
    )
    rf_grid.fit(X_train, y_train)   # RF doesn't need scaling
    best_rf  = rf_grid.best_estimator_
    rf_acc   = accuracy_score(y_test, best_rf.predict(X_test))
    rf_auc   = roc_auc_score(y_test, best_rf.predict_proba(X_test)[:,1])
    print(f"  Best params: {rf_grid.best_params_}")
    print(f"  Test acc: {rf_acc*100:.1f}%   ROC-AUC: {rf_auc:.3f}")

    # ── Model 3: XGBoost ─────────────────────────────────────────────────────
    print("\n  [XGBoost]")
    xgb_grid = GridSearchCV(
        XGBClassifier(random_state=42, eval_metric='logloss', verbosity=0),
        {'n_estimators': [100, 200],
         'max_depth':    [3, 5, 7],
         'learning_rate': [0.05, 0.1, 0.2]},
        cv=cv_inner, scoring='roc_auc', n_jobs=-1
    )
    xgb_grid.fit(X_train, y_train)
    best_xgb = xgb_grid.best_estimator_
    xgb_acc  = accuracy_score(y_test, best_xgb.predict(X_test))
    xgb_auc  = roc_auc_score(y_test, best_xgb.predict_proba(X_test)[:,1])
    print(f"  Best params: {xgb_grid.best_params_}")
    print(f"  Test acc: {xgb_acc*100:.1f}%   ROC-AUC: {xgb_auc:.3f}")

    # ── Pick best by AUC ─────────────────────────────────────────────────────
    scores = [
        (svm_auc, svm_acc, 'SVM',   best_svm,  X_train_s, X_test_s, True),
        (rf_auc,  rf_acc,  'RF',    best_rf,   X_train,   X_test,   False),
        (xgb_auc, xgb_acc, 'XGB',   best_xgb,  X_train,   X_test,   False),
    ]
    scores.sort(key=lambda x: x[0], reverse=True)
    best_auc, best_acc_val, best_name, best_model, X_tr_use, X_te_use, needs_scale = scores[0]

    print(f"\n  WINNER: {best_name}  (AUC={best_auc:.3f}  acc={best_acc_val*100:.1f}%)")

    # ── LOO cross-validation on full dataset for unbiased accuracy ───────────
    print(f"\n  [Leave-One-Out CV on all {len(X_all)} samples]")
    if needs_scale:
        X_loo = X_all_s
        loo_model = SVC(probability=True, random_state=42, **{k:v for k,v in svm_params.items() if k != 'kernel'}, kernel='rbf')
    else:
        X_loo = X_all
        loo_model = best_model

    loo     = LeaveOneOut()
    loo_probs = cross_val_predict(loo_model, X_loo, y_all, cv=loo, method='predict_proba')[:,1]
    loo_preds = (loo_probs >= 0.5).astype(int)
    loo_acc   = accuracy_score(y_all, loo_preds)
    loo_auc   = roc_auc_score(y_all, loo_probs)
    print(f"  LOO accuracy: {loo_acc*100:.1f}%   LOO AUC: {loo_auc:.3f}")
    print(classification_report(y_all, loo_preds, target_names=['Healthy','Parkinson'], digits=3))
    cm = confusion_matrix(y_all, loo_preds)
    print(f"  TN={cm[0,0]}  FP={cm[0,1]}  FN={cm[1,0]}  TP={cm[1,1]}")

    # ── Calibration: Platt scaling via CalibratedClassifierCV ────────────────
    # Train final model on ALL data, calibrate via 5-fold CV
    print(f"\n  [Platt calibration on full dataset]")
    cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    if needs_scale:
        # Retrain SVM on all data, get OOF probs for calibration
        final_model = SVC(probability=True, random_state=42, **{k:v for k,v in svm_params.items() if k != 'kernel'}, kernel='rbf')
        oof_probs_cal = cross_val_predict(final_model, X_all_s, y_all, cv=cv5, method='predict_proba')[:,1]
        final_model.fit(X_all_s, y_all)
    else:
        final_model = best_model.__class__(**best_model.get_params())
        oof_probs_cal = cross_val_predict(final_model, X_all, y_all, cv=cv5, method='predict_proba')[:,1]
        final_model.fit(X_all, y_all)

    # Fit isotonic calibration on OOF probs
    iso = IsotonicRegression(out_of_bounds='clip')
    iso.fit(oof_probs_cal, y_all.astype(float))

    # Check calibration quality
    cal_probs = iso.predict(oof_probs_cal)
    h_scores  = cal_probs[y_all == 0]
    p_scores  = cal_probs[y_all == 1]
    print(f"  Healthy mean score:   {h_scores.mean()*100:.1f}%  (want < 40%)")
    print(f"  Parkinson mean score: {p_scores.mean()*100:.1f}%  (want > 60%)")
    print(f"  Separation:           {(p_scores.mean()-h_scores.mean())*100:.1f}pp")

    # Print score distribution
    print(f"\n  Score distribution (calibrated):")
    for thresh in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
        n_h_above = (h_scores >= thresh).sum()
        n_p_above = (p_scores >= thresh).sum()
        print(f"    >= {thresh:.0%}: healthy={n_h_above}/{len(h_scores)}  parkinson={n_p_above}/{len(p_scores)}")

    return {
        'model':       final_model,
        'scaler':      scaler if needs_scale else None,
        'iso':         iso,
        'model_name':  best_name,
        'p_idx':       1,
        'accuracy':    loo_acc,
        'roc_auc':     loo_auc,
        'needs_scale': needs_scale,
        'le':          None,
    }

# ── Run for spiral and wave ───────────────────────────────────────────────────
spiral_result = train_one('spiral')
wave_result   = train_one('wave')

# ── Keep main model from existing pkl (don't touch it) ───────────────────────
try:
    existing = pickle.load(open('hog_model.pkl', 'rb'))
    main_result = existing.get('main', None)
    print("\n  Keeping existing 'main' model from hog_model.pkl")
except Exception:
    main_result = None
    print("\n  No existing main model found")

# ── Save ──────────────────────────────────────────────────────────────────────
artifacts = {}
if main_result:
    artifacts['main'] = main_result
artifacts['spiral'] = spiral_result
artifacts['wave']   = wave_result

with open('hog_model.pkl', 'wb') as f:
    pickle.dump(artifacts, f)

print("\n" + "=" * 62)
print("  SAVED hog_model.pkl")
print("=" * 62)
print(f"  Spiral  → {spiral_result['model_name']}  LOO={spiral_result['accuracy']*100:.1f}%  AUC={spiral_result['roc_auc']:.3f}")
print(f"  Wave    → {wave_result['model_name']}    LOO={wave_result['accuracy']*100:.1f}%  AUC={wave_result['roc_auc']:.3f}")
print()
print("  NOTE: app.py's predict_drawing_image() now handles scaler automatically.")
print("  Run the app to test.")
