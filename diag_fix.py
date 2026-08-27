"""Verify the new preprocessing on training images + simulated blue ink"""
import cv2, numpy as np, pickle
from skimage import feature as skfeature
from PIL import Image

hog_art = pickle.load(open('hog_model.pkl','rb'))
art   = hog_art['spiral']
model = art['model']
iso   = art.get('iso')

def new_preprocess(pil_img):
    img  = np.array(pil_img.convert('RGB'))
    img  = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    ink_mask = 255 - np.min(img, axis=2)
    gray = ink_mask.astype(np.float32)
    p99  = np.percentile(gray, 99)
    if p99 > 0:
        gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    else:
        gray = gray.astype(np.uint8)
    gray   = cv2.resize(gray, (200, 200))
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    return thresh

def score(pil_img):
    thresh   = new_preprocess(pil_img)
    dark_pct = (thresh == 255).mean() * 100
    h        = skfeature.hog(thresh, orientations=9, pixels_per_cell=(10,10),
                              cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')
    raw  = model.predict_proba(h.reshape(1,-1))[0][1]
    cal  = float(iso.predict([raw])[0]) if iso else raw
    return raw, cal, dark_pct

print('=== HEALTHY training images (should stay < 50%) ===')
import os
hs = []
for f in sorted(os.listdir('archive/spiral/testing/healthy'))[:10]:
    if not f.endswith('.png'): continue
    pil = Image.open(f'archive/spiral/testing/healthy/{f}')
    raw, cal, dp = score(pil)
    hs.append(cal)
    tag = 'OK' if cal < 0.5 else 'WRONG'
    print(f'  {f:<22} dark={dp:.1f}%  raw={raw*100:.0f}%  cal={cal*100:.0f}%  [{tag}]')
print(f'  Mean: {np.mean(hs)*100:.1f}%')

print('\n=== PARKINSON training images (should stay >= 50%) ===')
ps = []
for f in sorted(os.listdir('archive/spiral/testing/parkinson'))[:10]:
    if not f.endswith('.png'): continue
    pil = Image.open(f'archive/spiral/testing/parkinson/{f}')
    raw, cal, dp = score(pil)
    ps.append(cal)
    tag = 'OK' if cal >= 0.5 else 'WRONG'
    print(f'  {f:<22} dark={dp:.1f}%  raw={raw*100:.0f}%  cal={cal*100:.0f}%  [{tag}]')
print(f'  Mean: {np.mean(ps)*100:.1f}%')

print(f'\nSeparation: {(np.mean(ps)-np.mean(hs))*100:.1f}pp  (was 40pp before fix)')

# Simulate blue-ink version of a healthy spiral
print('\n=== SIMULATED BLUE INK on healthy spiral ===')
img = cv2.imread('archive/spiral/testing/healthy/V01HE01.png')
# Make it blue: where pixels are dark (ink), change to blue
blue = img.copy()
dark = (cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) < 128)
blue[dark] = [180, 30, 30]  # BGR blue
pil_blue = Image.fromarray(cv2.cvtColor(blue, cv2.COLOR_BGR2RGB))
raw, cal, dp = score(pil_blue)
print(f'  Blue-ink healthy: dark={dp:.1f}%  cal={cal*100:.0f}%  => {"PARKINSON" if cal>=0.5 else "healthy (correct)"}')
