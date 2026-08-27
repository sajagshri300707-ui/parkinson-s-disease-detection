"""
Retrain on parselmouth-compatible features.
Uses only features that parselmouth/Praat can extract at inference time,
trained from the same CSV (which was also Praat-extracted) so train/infer
features are perfectly aligned.
"""
import numpy as np
import pandas as pd
import pickle
import warnings
warnings.filterwarnings('ignore')

from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import RobustScaler
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, VotingClassifier
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, roc_auc_score, classification_report, confusion_matrix
from sklearn.feature_selection import SelectFromModel
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE
from prior_correction import PriorCorrectedModel

print("=" * 65)
print("  Retrain — parselmouth-compatible features")
print("=" * 65)

df = pd.read_csv("pd_speech_features (1).csv", header=1)
print(f"Dataset: {df.shape}")
print(f"Class balance:\n{df['class'].value_counts().to_string()}")

# ── Parselmouth-compatible feature list ───────────────────────────────────────
# Every feature here has a direct Praat equivalent that parselmouth computes
# with the same algorithm and same numerical scale as the training data.
FEATURES = [
    # Jitter — exact Praat jitter functions
    'locPctJitter', 'locAbsJitter', 'rapJitter', 'ppq5Jitter', 'ddpJitter',
    # Shimmer — exact Praat shimmer functions
    'locShimmer', 'locDbShimmer', 'apq3Shimmer', 'apq5Shimmer',
    'apq11Shimmer', 'ddaShimmer',
    # Harmonicity (HNR) — Praat "To Harmonicity (cc)"
    'meanAutoCorrHarmonicity', 'meanNoiseToHarmHarmonicity',
    'meanHarmToNoiseHarmonicity',
    # Pulses — from Praat PointProcess
    'numPulses', 'numPeriodsPulses', 'meanPeriodPulses', 'stdDevPeriodPulses',
    # Intensity — Praat "To Intensity"
    'minIntensity', 'maxIntensity', 'meanIntensity',
    # Formants — Praat "To Formant (burg)"
    'f1', 'f2', 'f3', 'f4', 'b1', 'b2', 'b3', 'b4',
    # Nonlinear dynamics
    'PPE', 'DFA', 'RPDE',
    # MFCC means — calibrated to match training scale
    'mean_MFCC_0th_coef', 'mean_MFCC_1st_coef', 'mean_MFCC_2nd_coef',
    'mean_MFCC_3rd_coef', 'mean_MFCC_4th_coef', 'mean_MFCC_5th_coef',
    'mean_MFCC_6th_coef', 'mean_MFCC_7th_coef', 'mean_MFCC_8th_coef',
    'mean_MFCC_9th_coef', 'mean_MFCC_10th_coef', 'mean_MFCC_11th_coef',
    'mean_MFCC_12th_coef',
    # Log energy
    'mean_Log_energy',
]

available = [f for f in FEATURES if f in df.columns]
print(f"\nFeatures: {len(available)}")

X = df[available].fillna(df[available].median(numeric_only=True))
y = df['class'].astype(int)

# ── Split ─────────────────────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"Train: {len(X_train)}  Test: {len(X_test)}")

# ── Scale ─────────────────────────────────────────────────────────────────────
scaler     = RobustScaler()
X_train_s  = scaler.fit_transform(X_train)
X_test_s   = scaler.transform(X_test)

# ── SMOTE ─────────────────────────────────────────────────────────────────────
sm            = SMOTE(random_state=42)
X_train_b, y_train_b = sm.fit_resample(X_train_s, y_train)
print(f"After SMOTE: {dict(zip(*np.unique(y_train_b, return_counts=True)))}")

# ── Feature selection ─────────────────────────────────────────────────────────
et       = ExtraTreesClassifier(n_estimators=300, random_state=42, n_jobs=-1)
et.fit(X_train_b, y_train_b)
selector = SelectFromModel(et, threshold='mean', prefit=True)
X_tr_sel = selector.transform(X_train_b)
X_te_sel = selector.transform(X_test_s)
sel_feat = [f for f, keep in zip(available, selector.get_support()) if keep]
print(f"Selected {len(sel_feat)} / {len(available)} features: {sel_feat}")

# ── Train ─────────────────────────────────────────────────────────────────────
cv5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

rf = RandomForestClassifier(
    n_estimators=500, max_depth=None, min_samples_split=2,
    class_weight='balanced', random_state=42, n_jobs=-1
)
rf.fit(X_tr_sel, y_train_b)
rf_acc = accuracy_score(y_test, rf.predict(X_te_sel))
rf_auc = roc_auc_score(y_test, rf.predict_proba(X_te_sel)[:,1])
print(f"\nRandom Forest:   Acc={rf_acc:.4f}  AUC={rf_auc:.4f}")

xgb = XGBClassifier(
    n_estimators=500, max_depth=6, learning_rate=0.03,
    subsample=0.8, colsample_bytree=0.8,
    scale_pos_weight=(y_train_b==0).sum()/(y_train_b==1).sum(),
    eval_metric='logloss', random_state=42, n_jobs=-1, verbosity=0
)
xgb.fit(X_tr_sel, y_train_b)
xgb_acc = accuracy_score(y_test, xgb.predict(X_te_sel))
xgb_auc = roc_auc_score(y_test, xgb.predict_proba(X_te_sel)[:,1])
print(f"XGBoost:         Acc={xgb_acc:.4f}  AUC={xgb_auc:.4f}")

svm = SVC(
    kernel='rbf', C=10, gamma='scale',
    probability=True, class_weight='balanced', random_state=42
)
svm.fit(X_tr_sel, y_train_b)
svm_acc = accuracy_score(y_test, svm.predict(X_te_sel))
svm_auc = roc_auc_score(y_test, svm.predict_proba(X_te_sel)[:,1])
print(f"SVM:             Acc={svm_acc:.4f}  AUC={svm_auc:.4f}")

ens = VotingClassifier(
    estimators=[('rf', rf), ('xgb', xgb), ('svm', svm)],
    voting='soft', n_jobs=-1
)
ens.fit(X_tr_sel, y_train_b)
ens_acc = accuracy_score(y_test, ens.predict(X_te_sel))
ens_auc = roc_auc_score(y_test, ens.predict_proba(X_te_sel)[:,1])
print(f"Ensemble:        Acc={ens_acc:.4f}  AUC={ens_auc:.4f}")

# ── Pick best by AUC ─────────────────────────────────────────────────────────
candidates = {
    'Random Forest': (rf,  rf_acc,  rf_auc),
    'XGBoost':       (xgb, xgb_acc, xgb_auc),
    'SVM':           (svm, svm_acc, svm_auc),
    'Ensemble':      (ens, ens_acc, ens_auc),
}
best_name, (best_model, best_acc, best_auc) = max(
    candidates.items(), key=lambda x: x[1][2]   # sort by AUC
)
print(f"\nBest: {best_name}  Acc={best_acc:.4f}  AUC={best_auc:.4f}")
y_pred = best_model.predict(X_te_sel)
print(classification_report(y_test, y_pred, target_names=['Healthy', "Parkinson's"]))
cm = confusion_matrix(y_test, y_pred)
print(f"Confusion: TN={cm[0,0]} FP={cm[0,1]} FN={cm[1,0]} TP={cm[1,1]}")

# ── Check what the model predicts on training medians ────────────────────────
med_vec  = scaler.center_.reshape(1, -1)
med_sel  = selector.transform(med_vec)
raw_prob = best_model.predict_proba(med_sel)[0]
print(f"\nRaw model training-median → P(Parkinson's) = {raw_prob[1]*100:.1f}%")

# ── Apply prior correction and save ──────────────────────────────────────────
corrected = PriorCorrectedModel(best_model, train_prior=0.746, target_prior=0.5)
cor_prob  = corrected.predict_proba(med_sel)[0]
cor_acc   = accuracy_score(y_test, corrected.predict(X_te_sel))
cor_auc   = roc_auc_score(y_test, corrected.predict_proba(X_te_sel)[:,1])
print(f"Corrected training-median → P(Parkinson's) = {cor_prob[1]*100:.1f}%  (target ~50%)")
print(f"Corrected Acc={cor_acc:.4f}  AUC={cor_auc:.4f}")

artifacts = {
    'model':             corrected,
    'scaler':            scaler,
    'selector':          selector,
    'selected_features': sel_feat,
    'all_features':      available,
    'model_name':        best_name + ' (prior-corrected)',
    'accuracy':          cor_acc,
    'roc_auc':           cor_auc,
    'feature_set':       'parselmouth_v3',
}
with open('best_model.pkl', 'wb') as f:
    pickle.dump(artifacts, f)

print(f"\n✅  Saved best_model.pkl  ({artifacts['model_name']}, {len(sel_feat)} features)")
print(f"   Run: python -m streamlit run app.py")
