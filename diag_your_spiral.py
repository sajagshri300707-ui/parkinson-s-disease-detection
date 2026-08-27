"""
Deep diagnosis - compare your spiral vs training images step by step
"""
import cv2, numpy as np, pickle, os
from skimage import feature as skfeature
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

hog_art = pickle.load(open('hog_model.pkl','rb'))
art   = hog_art['spiral']
model = art['model']
iso   = art.get('iso')

def process(path):
    img  = cv2.imread(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (200, 200))
    t    = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    h    = skfeature.hog(t, orientations=9, pixels_per_cell=(10,10),
                          cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')
    raw  = model.predict_proba(h.reshape(1,-1))[0][1]
    cal  = float(iso.predict([raw])[0]) if iso else raw

    # stats
    val, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    dark_pct = (t == 255).mean() * 100
    return {
        'gray': gray, 'thresh': t,
        'mean': gray.mean(), 'std': gray.std(),
        'otsu_val': val, 'dark_pct': dark_pct,
        'raw': raw, 'cal': cal
    }

# find your spiral
your_file = None
for f in ['my_spiral.png','spiral.png','test_spiral.png','spiral.jpg','my_spiral.jpg']:
    if os.path.exists(f):
        your_file = f
        break

paths = {
    'Training HEALTHY (V01HE01)': 'archive/spiral/testing/healthy/V01HE01.png',
    'Training PARKINSON (V03PE04)': 'archive/spiral/testing/parkinson/V03PE04.png',
}
if your_file:
    paths[f'YOUR SPIRAL ({your_file})'] = your_file

results = {}
for label, path in paths.items():
    r = process(path)
    results[label] = r
    print(f'\n{label}')
    print(f'  Background mean:  {r["mean"]:.0f}  (need >220 for clean white)')
    print(f'  Otsu threshold:   {r["otsu_val"]:.0f}')
    print(f'  Dark pixel %:     {r["dark_pct"]:.1f}%  (training = 4-6%, yours = ?)')
    print(f'  HOG raw score:    {r["raw"]*100:.1f}%')
    print(f'  Calibrated:       {r["cal"]*100:.1f}%  => {"PARKINSON" if r["cal"]>=0.5 else "healthy"}')

# save visual comparison
n = len(results)
fig, axes = plt.subplots(2, n, figsize=(n*4, 8))
for i, (label, r) in enumerate(results.items()):
    axes[0,i].imshow(r['gray'], cmap='gray', vmin=0, vmax=255)
    axes[0,i].set_title(f'{label}\nmean={r["mean"]:.0f}', fontsize=8)
    axes[0,i].axis('off')
    axes[1,i].imshow(r['thresh'], cmap='gray')
    axes[1,i].set_title(f'After Otsu (dark={r["dark_pct"]:.1f}%)\nraw={r["raw"]*100:.0f}% cal={r["cal"]*100:.0f}%', fontsize=8)
    axes[1,i].axis('off')

plt.tight_layout()
plt.savefig('spiral_debug.png', dpi=120)
print('\nSaved spiral_debug.png — open it to see what the model actually sees')

# KEY diagnosis
print('\n=== KEY ISSUE ===')
print('Training images: BLACK pen on WHITE paper (drawn with felt-tip marker)')
print('Your image:      BLUE ink on white paper')
print()
print('After grayscale conversion:')
print('  Black ink -> very dark (value ~20-40)')  
print('  Blue ink  -> medium dark (value ~80-120) — less contrast after grayscale!')
print()
print('Blue ink in grayscale looks LIGHTER than black ink.')
print('This makes Otsu threshold behave differently — strokes appear thinner/weaker.')
print('HOG gradient magnitudes are LOWER -> model sees a weaker spiral -> healthy bias')
