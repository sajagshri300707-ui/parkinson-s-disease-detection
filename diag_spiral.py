import pickle, numpy as np, cv2, os
from skimage import feature as skfeature

hog_art = pickle.load(open('hog_model.pkl','rb'))
art   = hog_art['spiral']
model = art['model']
iso   = art.get('iso')

print('=== MODEL INFO ===')
print('Type:', type(model).__name__)
print('Has ISO:', iso is not None)
print('p_idx:', art.get('p_idx'))

def score(path):
    img  = cv2.imread(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (200, 200))
    t    = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    h    = skfeature.hog(t, orientations=9, pixels_per_cell=(10,10),
                          cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')
    raw  = model.predict_proba(h.reshape(1,-1))[0][1]
    cal  = float(iso.predict([raw])[0]) if iso else raw
    return raw, cal

print('\n=== HEALTHY TEST ===')
s = []
for f in sorted(os.listdir('archive/spiral/testing/healthy'))[:8]:
    if not f.endswith('.png'): continue
    raw, cal = score(f'archive/spiral/testing/healthy/{f}')
    s.append(cal)
    tag = 'WRONG-PARKINSON' if cal >= 0.5 else 'correct-healthy'
    print(f'  {f:<25} raw={raw*100:.0f}%  cal={cal*100:.0f}%  [{tag}]')
print(f'  Mean healthy cal: {np.mean(s)*100:.1f}%')

print('\n=== PARKINSON TEST ===')
s2 = []
for f in sorted(os.listdir('archive/spiral/testing/parkinson'))[:8]:
    if not f.endswith('.png'): continue
    raw, cal = score(f'archive/spiral/testing/parkinson/{f}')
    s2.append(cal)
    tag = 'correct-parkinson' if cal >= 0.5 else 'WRONG-healthy'
    print(f'  {f:<25} raw={raw*100:.0f}%  cal={cal*100:.0f}%  [{tag}]')
print(f'  Mean parkinson cal: {np.mean(s2)*100:.1f}%')

print(f'\nSeparation: {(np.mean(s2)-np.mean(s))*100:.1f}pp')
