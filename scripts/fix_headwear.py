"""Repair matte drop-outs on a red/white shemagh against a green/yellow backdrop.
In the head/headwear region only (head columns +/-120 px, top 520 rows of the silhouette):
  alpha = max(rvm alpha, colour key for shemagh red/white near the silhouette), then a short temporal max.
fix_headwear.py <video.mp4> <rvm_dir> <out_dir>"""
import sys, os, shutil
import numpy as np, cv2

vid, rdir, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
cap = cv2.VideoCapture(vid); F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
N = len(F)
A = [cv2.imread(f"{rdir}/a_{i:04d}.png", 0).astype(np.float32) / 255 for i in range(N)]
H, W = A[0].shape
ell = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))

def region(a):
    rows = np.where(a.max(1) > 0.5)[0]; top = rows.min()
    hc = np.where((a[top:top + 150] > 0.5).any(0))[0]
    reg = np.zeros((H, W), np.float32)
    reg[max(top - 10, 0):top + 520, max(hc.min() - 120, 0):min(hc.max() + 120, W)] = 1
    return cv2.GaussianBlur(reg, (0, 0), 12)

KEY = []
for i in range(N):
    f = F[i].astype(np.int32); B_, G_, R_ = f[..., 0], f[..., 1], f[..., 2]
    red = (R_ - G_ > 28) & (R_ > 120)
    white = (B_ > 165) & (np.abs(R_ - B_) < 45) & (np.abs(G_ - B_) < 45)          # neutral white (backdrop is green/yellow, low blue)
    key = (red | white).astype(np.uint8)
    key = cv2.morphologyEx(key, cv2.MORPH_CLOSE, ell)                             # checker -> solid cloth
    near = cv2.dilate((A[i] > 0.3).astype(np.uint8), np.ones((31, 31), np.uint8))   # only next to the silhouette
    key = (key & near).astype(np.float32)
    KEY.append(cv2.GaussianBlur(key, (0, 0), 1.2) * region(A[i]))
for i in range(N):
    k = np.max(np.stack(KEY[max(0, i - 2):i + 3]), 0)                             # short temporal max -> no flicker
    a = np.maximum(A[i], k)
    cv2.imwrite(f"{out}/a_{i:04d}.png", (np.clip(a, 0, 1) * 255).astype(np.uint8))
    shutil.copy(f"{rdir}/f_{i:04d}.png", f"{out}/f_{i:04d}.png")
print("fixed", N)
