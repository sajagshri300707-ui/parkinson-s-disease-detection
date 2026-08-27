"""
Test the DenseNet model on the spiral test set and compare to HOG.
Also test with a simulated blue-ink spiral.
"""
import os, cv2, numpy as np, pickle
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

from skimage import feature as skfeature
from PIL import Image

print("Loading DenseNet...")
import tensorflow as tf
tf.get_logger().setLevel('ERROR')
densenet = tf.keras.models.load_model('archive/custom_densenet_model.h5')
print(f"Input shape: {densenet.input_shape}")
print(f"Output shape: {densenet.output_shape}")
print(f"Layers: {len(densenet.layers)}")

print("\nLoading HOG model...")
hog_art = pickle.load(open('hog_model.pkl','rb'))
art   = hog_art['spiral']
hog_model = art['model']
iso   = art.get('iso')

# ── Preprocessors ────────────────────────────────────────────────────────────

def hog_preprocess(path):
    img  = cv2.imread(path)
    # NEW preprocessing (blue-ink fix)
    ink  = 255 - np.min(img, axis=2)
    gray = ink.astype(np.float32)
    p99  = np.percentile(gray, 99)
    if p99 > 0: gray = np.clip(gray / p99 * 255, 0, 255).astype(np.uint8)
    gray = cv2.resize(gray, (200, 200))
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    h   = skfeature.hog(thresh, orientations=9, pixels_per_cell=(10,10),
                         cells_per_block=(2,2), transform_sqrt=True, block_norm='L1')
    raw = hog_model.predict_proba(h.reshape(1,-1))[0][1]
    cal = float(iso.predict([raw])[0]) if iso else raw
    return cal

def densenet_preprocess(path):
    """Match whatever the DenseNet was trained on."""
    img = cv2.imread(path)
    inp_shape = densenet.input_shape[1:3]  # (H, W)
    img = cv2.resize(img, (inp_shape[1], inp_shape[0]))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = img.astype(np.float32) / 255.0
    out = densenet.predict(np.expand_dims(img, 0), verbose=0)
    # Handle sigmoid (1 output) or softmax (2 outputs)
    if out.shape[-1] == 1:
        return float(out[0, 0])
    else:
        return float(out[0, 1])  # class 1 = parkinson

# ── Test on spiral test set ───────────────────────────────────────────────────

def run_test(folder, true_label):
    files = [f for f in sorted(os.listdir(folder)) if f.endswith('.png')][:15]
    hog_correct = 0; dn_correct = 0
    print(f"\n{'File':<25} {'HOG':>8} {'DenseNet':>10} {'True':>8}")
    print("-" * 55)
    for f in files:
        path = os.path.join(folder, f)
        hog_p = hog_preprocess(path)
        dn_p  = densenet_preprocess(path)
        hog_pred = 'park' if hog_p >= 0.5 else 'hlth'
        dn_pred  = 'park' if dn_p  >= 0.5 else 'hlth'
        hog_ok = '✓' if hog_pred[0] == true_label[0] else '✗'
        dn_ok  = '✓' if dn_pred[0]  == true_label[0] else '✗'
        hog_correct += hog_pred[0] == true_label[0]
        dn_correct  += dn_pred[0]  == true_label[0]
        print(f"  {f:<23} {hog_p*100:>6.0f}%{hog_ok}  {dn_p*100:>8.0f}%{dn_ok}")
    print(f"  {'Accuracy':<23} {hog_correct/len(files)*100:>6.0f}%    {dn_correct/len(files)*100:>8.0f}%")
    return hog_correct/len(files), dn_correct/len(files)

print("\n" + "="*55)
print("  SPIRAL TEST SET COMPARISON: HOG vs DenseNet")
print("="*55)

h_hog, h_dn = run_test('archive/spiral/testing/healthy',  'healthy')
p_hog, p_dn = run_test('archive/spiral/testing/parkinson','parkinson')

print(f"\n{'Overall HOG accuracy:':<30} {(h_hog+p_hog)/2*100:.1f}%")
print(f"{'Overall DenseNet accuracy:':<30} {(h_dn+p_dn)/2*100:.1f}%")

# ── Test on archive/Dataset (DenseNet's own training domain) ─────────────────
print("\n\n" + "="*55)
print("  ARCHIVE/DATASET (DenseNet training domain)")
print("="*55)

def test_dataset(folder, true_label, n=15):
    files = [f for f in sorted(os.listdir(folder)) if f.endswith('.png')][:n]
    dn_correct = 0
    for f in files:
        path = os.path.join(folder, f)
        dn_p = densenet_preprocess(path)
        dn_pred = 'Parkinson' if dn_p >= 0.5 else 'Healthy'
        dn_correct += dn_pred.lower()[:1] == true_label.lower()[:1]
    print(f"  {true_label}: {dn_correct}/{n} = {dn_correct/n*100:.0f}%")

test_dataset('archive/Dataset/Dataset/Healthy',   'Healthy')
test_dataset('archive/Dataset/Dataset/Parkinson', 'Parkinson')

print("\n=== VERDICT ===")
print(f"HOG on spiral test:     {(h_hog+p_hog)/2*100:.1f}%")
print(f"DenseNet on spiral test:{(h_dn+p_dn)/2*100:.1f}%")
if (h_dn+p_dn)/2 > (h_hog+p_hog)/2:
    print("DenseNet is BETTER on this dataset -> worth integrating")
else:
    print("DenseNet is NOT better on spiral test images")
    print("It may have overfit to archive/Dataset style or a different domain")
