"""Quick smoke-test of the new hog_model.pkl using the same pipeline as app.py"""
import cv2, numpy as np, pickle, os
from skimage import feature as skfeature
from PIL import Image

hog_art = pickle.load(open('hog_model.pkl', 'rb'))

def preprocess(pil_img):
    img      = np.array(pil_img.convert('RGB'))
    img      = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    ink      = 255 - np.min(img, axis=2)
    gray     = ink.astype(np.float32)
    p99      = np.percentile(gray, 99)
    if p99 > 0: gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:       gray = gray.astype(np.uint8)
    gray     = cv2.resize(gray, (200, 200))
    thresh   = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    return skfeature.hog(thresh, orientations=9, pixels_per_cell=(10,10),
                          cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')

def predict(pil_img, draw_type='spiral'):
    art    = hog_art[draw_type]
    feat   = preprocess(pil_img).reshape(1, -1)
    sc     = art.get('scaler')
    if sc: feat = sc.transform(feat)
    raw    = art['model'].predict_proba(feat)[0][1]
    iso    = art.get('iso')
    cal    = float(iso.predict([raw])[0]) if iso else raw
    return raw, cal

print("=== SPIRAL TEST (new model) ===")
correct = 0; total = 0
for cls, folder, true in [('healthy','archive/spiral/testing/healthy',0),
                            ('parkinson','archive/spiral/testing/parkinson',1)]:
    for f in sorted(os.listdir(folder))[:15]:
        if not f.endswith('.png'): continue
        pil = Image.open(os.path.join(folder, f))
        raw, cal = predict(pil, 'spiral')
        pred = 1 if cal >= 0.5 else 0
        ok   = pred == true
        correct += ok; total += 1
        tag = 'OK' if ok else 'WRONG'
        print(f"  {cls:<10} {f:<22} raw={raw*100:.0f}%  cal={cal*100:.0f}%  [{tag}]")

print(f"\n  Accuracy: {correct}/{total} = {correct/total*100:.1f}%")

print("\n=== HEALTHY MEAN vs PARKINSON MEAN ===")
h_scores, p_scores = [], []
for f in sorted(os.listdir('archive/spiral/testing/healthy'))[:15]:
    if not f.endswith('.png'): continue
    _, cal = predict(Image.open(f'archive/spiral/testing/healthy/{f}'), 'spiral')
    h_scores.append(cal)
for f in sorted(os.listdir('archive/spiral/testing/parkinson'))[:15]:
    if not f.endswith('.png'): continue
    _, cal = predict(Image.open(f'archive/spiral/testing/parkinson/{f}'), 'spiral')
    p_scores.append(cal)

print(f"  Healthy   mean: {np.mean(h_scores)*100:.1f}%")
print(f"  Parkinson mean: {np.mean(p_scores)*100:.1f}%")
print(f"  Separation:     {(np.mean(p_scores)-np.mean(h_scores))*100:.1f}pp")
