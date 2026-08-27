"""Test preprocessing pipeline on a spiral image."""
import cv2, numpy as np, sys, os, pickle
from skimage import feature as skfeature
from PIL import Image

def preprocess_for_hog(pil_img):
    img   = np.array(pil_img.convert('RGB'))
    img   = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    gray  = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray  = cv2.resize(gray, (256, 256))
    blur  = cv2.GaussianBlur(gray, (5, 5), 0)
    adapt = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 11, 2)
    clean = cv2.bitwise_not(adapt)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2,2))
    clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, kernel)
    white_bg = np.full_like(clean, 255)
    result   = cv2.bitwise_and(white_bg, cv2.bitwise_not(clean))
    result   = cv2.resize(result, (200, 200))
    thresh   = cv2.threshold(result, 127, 255, cv2.THRESH_BINARY_INV)[1]
    return thresh

if len(sys.argv) < 2:
    print("Usage: python test_preprocess.py <image_path>")
    sys.exit(0)

path = sys.argv[1]
pil  = Image.open(path)
proc = preprocess_for_hog(pil)

# Save preprocessed image
out_path = 'preprocessed_spiral.png'
cv2.imwrite(out_path, proc)
print(f"Saved preprocessed image to {out_path}")
print(f"White pixels: {(proc==255).mean()*100:.1f}%  Black pixels: {(proc==0).mean()*100:.1f}%")

# Now predict
hog_art = pickle.load(open('hog_model.pkl','rb'))
art     = hog_art['spiral']
hog     = skfeature.hog(proc, orientations=9, pixels_per_cell=(10,10),
                         cells_per_block=(2,2), transform_sqrt=True, block_norm="L1")
raw   = art['model'].predict_proba(hog.reshape(1,-1))[0][1]
cal   = float(art['iso'].predict([raw])[0])
print(f"Raw: {raw*100:.1f}%  Calibrated: {cal*100:.1f}%")
print(f"Result: {'PARKINSON' if cal>=0.5 else 'HEALTHY'}")
