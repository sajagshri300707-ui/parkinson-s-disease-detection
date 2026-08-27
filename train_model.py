"""
Parkinson's Disease Detection — High-Accuracy Training Pipeline
Techniques used:
  1. SMOTE oversampling  (fixes class imbalance: 564 vs 192)
  2. Robust feature scaling
  3. XGBoost + tuned Random Forest + SVM ensemble (VotingClassifier)
  4. GridSearchCV hyperparameter tuning on best single model
  5. SelectFromModel feature selection (mean threshold)
Run: python train_model.py
"""

import numpy as np
import pandas as pd
import pickle
import warnings
warnings.filterwarnings('ignore')

from sklearn.model_selection import (
    train_test_split, cross_val_score,
    StratifiedKFold, GridSearchCV
)
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import (
    RandomForestClassifier, GradientBoostingClassifier,
    VotingClassifier, ExtraTreesClassifier
)
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score, roc_auc_score,
    classification_report, confusion_matrix
)
from sklearn.feature_selection import SelectFromModel
from sklearn.pipeline import Pipeline

# Optional — install if missing: pip install imbalanced-learn xgboost
try:
    from imblearn.over_sampling import SMOTE
    HAS_SMOTE = True
except ImportError:
    HAS_SMOTE = False
    print("  [!] imbalanced-learn not found — skipping SMOTE. "
          "Run: pip install imbalanced-learn")

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except ImportError:
    HAS_XGB = False
    print("  [!] xgboost not found — will use GradientBoosting instead. "
          "Run: pip install xgboost")

print("=" * 62)
print("  Parkinson's Disease Detection — High-Accuracy Pipeline")
print("=" * 62)

# ── 1. Load ───────────────────────────────────────────────────────────────────
print("\n[1/7] Loading data...")
df = pd.read_csv("pd_speech_features (1).csv", header=1)
print(f"      Shape: {df.shape}")
print(f"      Class counts:\n{df['class'].value_counts().to_string()}")

# ── 2. Preprocess ─────────────────────────────────────────────────────────────
print("\n[2/7] Preprocessing...")
drop_cols = [c for c in ['id', 'gender'] if c in df.columns]
df = df.drop(columns=drop_cols)

X = df.drop(columns=['class'])
y = df['class'].astype(int)
X = X.fillna(X.median(numeric_only=True))

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"      Train: {X_train.shape[0]}  Test: {X_test.shape[0]}")

# ── 3. Scale ──────────────────────────────────────────────────────────────────
print("\n[3/7] Scaling (RobustScaler — handles outliers better)...")
scaler = RobustScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled  = scaler.transform(X_test)

# ── 4. SMOTE ──────────────────────────────────────────────────────────────────
if HAS_SMOTE:
    print("\n[4/7] Applying SMOTE to balance classes...")
    sm = SMOTE(random_state=42)
    X_train_bal, y_train_bal = sm.fit_resample(X_train_scaled, y_train)
    print(f"      After SMOTE: {dict(zip(*np.unique(y_train_bal, return_counts=True)))}")
else:
    print("\n[4/7] Skipping SMOTE (not installed)...")
    X_train_bal, y_train_bal = X_train_scaled, y_train

# ── 5. Feature Selection ──────────────────────────────────────────────────────
print("\n[5/7] Feature selection...")
et_sel = ExtraTreesClassifier(n_estimators=200, random_state=42, n_jobs=-1)
et_sel.fit(X_train_bal, y_train_bal)
selector = SelectFromModel(et_sel, threshold='mean', prefit=True)
X_train_sel = selector.transform(X_train_bal)
X_test_sel  = selector.transform(X_test_scaled)
selected_features = X.columns[selector.get_support()].tolist()
print(f"      Selected {len(selected_features)} / {X.shape[1]} features")

# ── 6. Model Training ─────────────────────────────────────────────────────────
print("\n[6/7] Training models...")

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# --- Random Forest (tuned) ---
print("      → Tuning Random Forest...")
rf_params = {
    'n_estimators': [300, 500],
    'max_depth': [None, 20],
    'min_samples_split': [2, 5],
    'max_features': ['sqrt', 'log2'],
}
rf_grid = GridSearchCV(
    RandomForestClassifier(random_state=42, n_jobs=-1, class_weight='balanced'),
    rf_params, cv=cv, scoring='accuracy', n_jobs=-1
)
rf_grid.fit(X_train_sel, y_train_bal)
best_rf = rf_grid.best_estimator_
rf_acc  = accuracy_score(y_test, best_rf.predict(X_test_sel))
rf_auc  = roc_auc_score(y_test, best_rf.predict_proba(X_test_sel)[:, 1])
print(f"         Best params: {rf_grid.best_params_}")
print(f"         Acc={rf_acc:.4f}  AUC={rf_auc:.4f}")

# --- Gradient Boosting / XGBoost ---
if HAS_XGB:
    print("      → Training XGBoost...")
    scale_pos = int((y_train_bal == 0).sum() / (y_train_bal == 1).sum())
    xgb = XGBClassifier(
        n_estimators=500,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        use_label_encoder=False,
        eval_metric='logloss',
        random_state=42,
        n_jobs=-1,
    )
    xgb.fit(X_train_sel, y_train_bal)
    xgb_acc = accuracy_score(y_test, xgb.predict(X_test_sel))
    xgb_auc = roc_auc_score(y_test, xgb.predict_proba(X_test_sel)[:, 1])
    print(f"         Acc={xgb_acc:.4f}  AUC={xgb_auc:.4f}")
    boosting_model = xgb
    boosting_name  = "XGBoost"
else:
    print("      → Training GradientBoosting...")
    gb = GradientBoostingClassifier(
        n_estimators=400, max_depth=5,
        learning_rate=0.05, subsample=0.8,
        random_state=42
    )
    gb.fit(X_train_sel, y_train_bal)
    gb_acc = accuracy_score(y_test, gb.predict(X_test_sel))
    gb_auc = roc_auc_score(y_test, gb.predict_proba(X_test_sel)[:, 1])
    print(f"         Acc={gb_acc:.4f}  AUC={gb_auc:.4f}")
    boosting_model = gb
    boosting_name  = "GradientBoosting"

# --- SVM (tuned) ---
print("      → Tuning SVM...")
svm_params = {'C': [1, 10, 50], 'gamma': ['scale', 'auto']}
svm_grid = GridSearchCV(
    SVC(kernel='rbf', probability=True, class_weight='balanced', random_state=42),
    svm_params, cv=cv, scoring='accuracy', n_jobs=-1
)
svm_grid.fit(X_train_sel, y_train_bal)
best_svm = svm_grid.best_estimator_
svm_acc  = accuracy_score(y_test, best_svm.predict(X_test_sel))
svm_auc  = roc_auc_score(y_test, best_svm.predict_proba(X_test_sel)[:, 1])
print(f"         Best params: {svm_grid.best_params_}")
print(f"         Acc={svm_acc:.4f}  AUC={svm_auc:.4f}")

# --- Ensemble VotingClassifier (soft voting) ---
print("      → Building Soft Voting Ensemble...")
ensemble = VotingClassifier(
    estimators=[
        ('rf',  best_rf),
        ('svm', best_svm),
        ('boost', boosting_model),
    ],
    voting='soft',
    n_jobs=-1
)
ensemble.fit(X_train_sel, y_train_bal)
ens_acc = accuracy_score(y_test, ensemble.predict(X_test_sel))
ens_auc = roc_auc_score(y_test, ensemble.predict_proba(X_test_sel)[:, 1])
print(f"         Acc={ens_acc:.4f}  AUC={ens_auc:.4f}")

# ── 7. Pick Best & Save ───────────────────────────────────────────────────────
print("\n[7/7] Selecting best model...")

candidates = {
    'Random Forest (tuned)':           (best_rf,        rf_acc,  rf_auc),
    f'{boosting_name}':                (boosting_model, xgb_acc if HAS_XGB else gb_acc,
                                                        xgb_auc if HAS_XGB else gb_auc),
    'SVM (tuned)':                     (best_svm,       svm_acc, svm_auc),
    'Soft Voting Ensemble':            (ensemble,       ens_acc, ens_auc),
}

print("\n  ┌─────────────────────────────────┬──────────┬──────────┐")
print("  │ Model                           │ Accuracy │  ROC-AUC │")
print("  ├─────────────────────────────────┼──────────┼──────────┤")
for name, (mdl, acc, auc) in candidates.items():
    marker = " ◄" if acc == max(v[1] for v in candidates.values()) else ""
    print(f"  │ {name:<31s} │  {acc:.4f}  │  {auc:.4f}  │{marker}")
print("  └─────────────────────────────────┴──────────┴──────────┘")

best_name, (best_model, best_acc, best_auc) = max(
    candidates.items(), key=lambda x: x[1][1]
)
print(f"\n  ✅ Best: {best_name}  Accuracy={best_acc:.4f}  AUC={best_auc:.4f}")

y_pred = best_model.predict(X_test_sel)
print("\n" + classification_report(y_test, y_pred, target_names=['Healthy', "Parkinson's"]))
cm = confusion_matrix(y_test, y_pred)
print(f"  Confusion Matrix: TN={cm[0,0]} FP={cm[0,1]} FN={cm[1,0]} TP={cm[1,1]}")

artifacts = {
    'model':             best_model,
    'scaler':            scaler,
    'selector':          selector,
    'selected_features': selected_features,
    'all_features':      X.columns.tolist(),
    'model_name':        best_name,
    'accuracy':          best_acc,
    'roc_auc':           best_auc,
}
with open('best_model.pkl', 'wb') as f:
    pickle.dump(artifacts, f)

print(f"\n  💾 Saved best_model.pkl")
print(f"  🚀 Run app:  python -m streamlit run app.py")
