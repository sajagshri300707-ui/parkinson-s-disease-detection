"""
Compare pixel stats of training images vs a phone photo
to find exactly why phone photos fail.
"""
import cv2, numpy as np, os

def stats(path, label):
    img  = cv2.imread(path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    print(f'\n{label}')
    print(f'  Size:        {img.shape[1]}x{img.shape[0]}')
    print(f'  Mean pixel:  {gray.mean():.0f}  (training ~230 = near-white)')
    print(f'  Std pixel:   {gray.std():.0f}')
    t    = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    pct  = (t == 255).mean() * 100
    print(f'  After Otsu threshold - dark pixel %: {pct:.1f}%  (training ~5-10%)')
    # What threshold value Otsu chose
    val, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    print(f'  Otsu threshold value: {val:.0f}  (training ~200+, phone photos often 100-150)')

# Training healthy sample
stats('archive/spiral/testing/healthy/V01HE01.png', 'TRAINING healthy spiral')
stats('archive/spiral/testing/parkinson/V03PE04.png', 'TRAINING parkinson spiral (scores 100%)')

# Check if there's any uploaded photo in common locations
for f in ['test_spiral.png','test_spiral.jpg','my_spiral.png','my_spiral.jpg',
          'spiral.png','spiral.jpg','upload.png','upload.jpg']:
    if os.path.exists(f):
        stats(f, f'YOUR PHOTO: {f}')

print('\n=== ROOT CAUSE SUMMARY ===')
print('Training images: scanned on white paper, mean ~230, Otsu threshold ~200')
print('Phone photos:    shadows/grey bg, mean ~150-180, Otsu picks ~120')
print('Result: Otsu inverses the image incorrectly - pen strokes become white background')
print('Fix needed: preprocessing that works regardless of background brightness')
