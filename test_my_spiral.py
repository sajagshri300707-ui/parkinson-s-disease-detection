"""Test what the model gives for a specific image file."""
import pickle, numpy as np, cv2, sys, os
from skimage import feature as skfeature

hog_art = pickle.load(open('hog_model.pkl','rb'))

def _apply_cal(raw, art):
    cal_obj = art.get('cal_obj')
    if cal_obj is None:
        iso = art.get('iso')
        return float(iso.predict([raw])[0]) if iso is not None else float(raw)
    kind, obj = cal_obj
    if kind == 'iso':
        return float(obj.predict([raw])[0])
    if kind == 'lr':
        return float(obj.predict_proba(np.array([[raw]]))[0, 1])
    return float(raw)

def predict(img_path, draw_type='spiral'):
    art      = hog_art[draw_type]
    model    = art['model']
    img      = cv2.imread(img_path)
    gray     = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray     = cv2.resize(gray, (200, 200))
    gray_t   = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    hog      = skfeature.hog(gray_t, orientations=9, pixels_per_cell=(10,10),
                              cells_per_block=(2,2), transform_sqrt=True, block_norm="L1")
    raw      = model.predict_proba(hog.reshape(1,-1))[0][1]
    cal      = _apply_cal(raw, art)
    label    = 'parkinson' if cal >= 0.5 else 'healthy'
    print(f"  Raw prob:  {raw*100:.1f}%")
    print(f"  Calibrated:{cal*100:.1f}%")
    print(f"  Result:    {label.upper()}")
    return cal

# Compare against actual training samples
print("="*50)
print("TRAINING SAMPLE SCORES (spiral):")
print("="*50)
base = 'archive/spiral'
healthy_scores, park_scores = [], []
for label, folder, scores in [('healthy', f'{base}/testing/healthy', healthy_scores),
                               ('parkinson', f'{base}/testing/parkinson', park_scores)]:
    files = [f for f in os.listdir(folder) if f.endswith('.png')][:5]
    for f in files:
        path = os.path.join(folder, f)
        art  = hog_art['spiral']
        img  = cv2.imread(path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, (200,200))
        gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
        hog  = skfeature.hog(gray, orientations=9, pixels_per_cell=(10,10),
                              cells_per_block=(2,2), transform_sqrt=True, block_norm="L1")
        raw  = art['model'].predict_proba(hog.reshape(1,-1))[0][1]
        cal  = _apply_cal(raw, art)
        scores.append(cal)
        print(f"  {label}/{f:<20}  {cal*100:.1f}%")

print(f"\nHealthy mean:   {np.mean(healthy_scores)*100:.1f}%")
print(f"Parkinson mean: {np.mean(park_scores)*100:.1f}%")

# Now test if an image path was provided
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    print(f"\n{'='*50}")
    print(f"YOUR IMAGE: {sys.argv[1]}")
    print(f"{'='*50}")
    predict(sys.argv[1], 'spiral')
