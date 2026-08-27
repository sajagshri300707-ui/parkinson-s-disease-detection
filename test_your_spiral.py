"""Test what the model sees when it processes your specific spiral"""
import cv2, numpy as np, pickle, os
from skimage import feature as skfeature
from PIL import Image

hog_art = pickle.load(open('hog_model.pkl', 'rb'))
art = hog_art['spiral']
model = art['model']
iso = art.get('iso')

def preprocess_and_score(path):
    img  = cv2.imread(path)
    if img is None:
        return None, None, None

    ink  = 255 - np.min(img, axis=2)
    gray = ink.astype(np.float32)
    p99  = np.percentile(gray, 99)
    if p99 > 0: gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:       gray = gray.astype(np.uint8)

    # stats before resize
    dark_pct = (gray > 127).mean() * 100

    gray   = cv2.resize(gray, (200, 200))
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    dark_after = (thresh == 255).mean() * 100

    hog_vec = skfeature.hog(thresh, orientations=9, pixels_per_cell=(10,10),
                             cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')
    sc = art.get('scaler')
    feat = hog_vec.reshape(1,-1)
    if sc: feat = sc.transform(feat)

    raw = model.predict_proba(feat)[0][1]
    cal = float(iso.predict([raw])[0]) if iso else raw
    return raw, cal, dark_pct, dark_after

# Check all images in current dir that look like spirals
print("=== SEARCHING FOR YOUR SPIRAL ===")
found = False
for f in os.listdir('.'):
    if f.lower().endswith(('.png','.jpg','.jpeg')) and os.path.isfile(f):
        raw, cal, dp, da = preprocess_and_score(f)
        if raw is not None:
            found = True
            print(f"{f}: raw={raw*100:.1f}%  cal={cal*100:.1f}%  dark={dp:.1f}%  dark_after_thresh={da:.1f}%")

if not found:
    print("No image files found in current directory.")
    print("Drop your spiral image here and run again, OR check the stats below.")

# Compare with training healthy images
print("\n=== HEALTHY TRAINING IMAGES (for comparison) ===")
h_scores = []
for f in sorted(os.listdir('archive/spiral/testing/healthy'))[:5]:
    if not f.endswith('.png'): continue
    raw, cal, dp, da = preprocess_and_score(f'archive/spiral/testing/healthy/{f}')
    h_scores.append(cal)
    print(f"  {f}: raw={raw*100:.1f}%  cal={cal*100:.1f}%  dark={dp:.1f}%")

print(f"\nHealthy mean: {np.mean(h_scores)*100:.1f}%")
print(f"\nIf your spiral scores >50%, the issue is likely:")
print("  1. Your drawing has more irregular strokes than healthy training images")
print("  2. The image has noise / artifacts after background removal")
print("  3. The spiral itself genuinely looks different from training healthy spirals")
