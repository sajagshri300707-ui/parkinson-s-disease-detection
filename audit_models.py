import pickle, numpy as np, os

# ── HOG model ─────────────────────────────────────────────────────────────────
hog = pickle.load(open('hog_model.pkl','rb'))
print('=== HOG MODEL ===')
for k, art in hog.items():
    mtype = type(art['model']).__name__
    acc   = art['accuracy']*100
    cal   = art.get('cal_obj', None)
    cal_t = cal[0] if cal else ('iso' if art.get('iso') else 'none')
    n_est = getattr(art['model'], 'n_estimators', '?')
    print(f'  [{k}]  model={mtype}  n_estimators={n_est}  acc={acc:.1f}%  cal={cal_t}')

# ── Speech model ───────────────────────────────────────────────────────────────
sp = pickle.load(open('best_model.pkl','rb'))
print('\n=== SPEECH MODEL ===')
mtype = type(sp['model']).__name__
sel   = sp.get('selected_features', sp.get('all_features', []))
print(f'  model={mtype}')
print(f'  selected_features={len(sel)}')
print(f'  accuracy={sp.get("accuracy", "?")}')
print(f'  roc_auc={sp.get("roc_auc", "?")}')
print(f'  keys={list(sp.keys())}')

# ── Drawing/tablet model ───────────────────────────────────────────────────────
dr = pickle.load(open('drawing_model.pkl','rb'))
print('\n=== DRAWING/TABLET MODEL ===')
print(f'  keys={list(dr.keys())}')
print(f'  kin_model={type(dr["kin_model"]).__name__}')
print(f'  kin_accuracy={dr.get("kin_accuracy","?")}')
print(f'  loo_accuracy={dr.get("loo_accuracy","?")}')

# ── Dataset sizes ──────────────────────────────────────────────────────────────
print('\n=== DATASET SIZES ===')
for folder, label in [
    ('archive/spiral/training/healthy',   'spiral/train/healthy'),
    ('archive/spiral/training/parkinson', 'spiral/train/parkinson'),
    ('archive/spiral/testing/healthy',    'spiral/test/healthy'),
    ('archive/spiral/testing/parkinson',  'spiral/test/parkinson'),
    ('archive/wave/training/healthy',     'wave/train/healthy'),
    ('archive/wave/training/parkinson',   'wave/train/parkinson'),
    ('archive/wave/testing/healthy',      'wave/test/healthy'),
    ('archive/wave/testing/parkinson',    'wave/test/parkinson'),
]:
    if os.path.exists(folder):
        n = len([f for f in os.listdir(folder) if f.endswith('.png')])
        print(f'  {label:<30} {n}')
    else:
        print(f'  {label:<30} NOT FOUND')

# ── Training script details ────────────────────────────────────────────────────
print('\n=== TRAIN_HOG_MODEL.PY QUICK SCAN ===')
with open('train_hog_model.py','r',encoding='utf-8') as f:
    src = f.read()
for line in src.split('\n'):
    if any(k in line for k in ['cross_val','GridSearch','n_estimators','SVM','C=','kernel=','accuracy','StratifiedKFold']):
        print(' ', line.strip())
