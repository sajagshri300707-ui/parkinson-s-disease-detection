"""
Check what archive/Dataset/Dataset actually contains vs archive/spiral
"""
import cv2, numpy as np, os

def sample_stats(folder, n=5):
    files = [f for f in sorted(os.listdir(folder)) if f.endswith('.png')][:n]
    for f in files:
        img  = cv2.imread(os.path.join(folder, f))
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Check if it looks like a spiral (mostly white with thin lines)
        # or something else
        mean = gray.mean()
        std  = gray.std()
        # count unique-ish regions
        edges = cv2.Canny(gray, 50, 150)
        edge_pct = (edges > 0).mean() * 100
        print(f"  {f:<30} size={img.shape[1]}x{img.shape[0]}  mean={mean:.0f}  std={std:.0f}  edge%={edge_pct:.1f}")

print("=== archive/Dataset/Dataset/Healthy (first 5) ===")
sample_stats('archive/Dataset/Dataset/Healthy')

print("\n=== archive/Dataset/Dataset/Parkinson (first 5) ===")
sample_stats('archive/Dataset/Dataset/Parkinson')

print("\n=== archive/spiral/training/healthy (first 5) ===")
sample_stats('archive/spiral/training/healthy')

print("\n=== archive/spiral/training/parkinson (first 5) ===")
sample_stats('archive/spiral/training/parkinson')

# Are they the same images?
print("\n=== FILENAME COMPARISON ===")
big_h = set(os.listdir('archive/Dataset/Dataset/Healthy'))
big_p = set(os.listdir('archive/Dataset/Dataset/Parkinson'))
sp_h  = set(os.listdir('archive/spiral/training/healthy'))
sp_p  = set(os.listdir('archive/spiral/training/parkinson'))
print(f"Big dataset: {len(big_h)} healthy, {len(big_p)} parkinson")
print(f"Spiral set:  {len(sp_h)} healthy, {len(sp_p)} parkinson")
print(f"Name overlap healthy: {len(big_h & sp_h)}")
print(f"Name overlap parkinson: {len(big_p & sp_p)}")

# Show what the big dataset filenames look like
print(f"\nBig healthy sample names: {sorted(big_h)[:5]}")
print(f"Spiral healthy sample names: {sorted(sp_h)[:5]}")

# Check if big dataset = spiral + wave combined
wv_h = set(os.listdir('archive/wave/training/healthy'))
wv_p = set(os.listdir('archive/wave/training/parkinson'))
print(f"\nWave set: {len(wv_h)} healthy, {len(wv_p)} parkinson")
print(f"Spiral+Wave healthy total: {len(sp_h)+len(wv_h)}")
print(f"Big dataset healthy: {len(big_h)}")
