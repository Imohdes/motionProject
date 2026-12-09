"""Rebuild the head/shemagh matte from the original frames with a colour classifier learned on good frames.
fix_headwear2.py <video.mp4> <rvm_dir> <out_dir> [--train 0:90:3] [--preview k,k,...]
In the head region alpha = max(rvm alpha, P(foreground | colour)); the foreground colour of the
recovered pixels is un-mixed from an estimate of the backdrop behind them."""
import sys, os
import numpy as np, cv2

vid, rdir, odir = sys.argv[1:4]
tr = sys.argv[sys.argv.index("--train") + 1] if "--train" in sys.argv else "0:90:3"
PREV = [int(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
os.makedirs(odir, exist_ok=True)

cap = cv2.VideoCapture(vid); V = []
while True:
    ok, f = cap.read()
    if not ok: break
    V.append(f)
N = len(V)
ra = lambda i: cv2.imread(f"{rdir}/a_{i:04d}.png", 0)
rf = lambda i: cv2.imread(f"{rdir}/f_{i:04d}.png")
Q = 6                                                   # 256/2^6... bins of 4 levels -> 64^3 LUT
def head_box(a):
    ys, xs = np.where(a > 128); top = ys.min(); cx = int(np.median(xs[ys < top + 60]))
    return max(0, top - 30), top + 560, max(0, cx - 280), cx + 280

# ---- learn P(fg | colour) from frames where the matte is clean
hf = np.zeros(64 ** 3); hb = np.zeros(64 ** 3)
s, e, st = (int(x) for x in tr.split(":"))
for i in range(s, min(e, N), st):
    a = ra(i); y0, y1, x0, x1 = head_box(a)
    I = V[i][y0:y1, x0:x1]; A = a[y0:y1, x0:x1]
    idx = ((I[..., 0] >> 2).astype(np.int64) << 12) | ((I[..., 1] >> 2).astype(np.int64) << 6) | (I[..., 2] >> 2)
    hf += np.bincount(idx[A > 250], minlength=64 ** 3); hb += np.bincount(idx[A < 5], minlength=64 ** 3)
# smooth the histograms in colour space so unseen colours get a sensible answer
def sm(h):
    h = h.reshape(64, 64, 64).astype(np.float32)
    g = lambda x: np.stack([cv2.GaussianBlur(s, (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE) for s in x])
    h = g(h)                                            # blur axes 1, 2
    h = g(h.transpose(1, 0, 2)).transpose(1, 0, 2)      # blur axis 0 (and 2 again, harmless)
    return h
hf, hb = sm(hf), sm(hb)
P = (hf + 1e-3) / (hf + hb + 2e-3)                     # 64^3 LUT
P[(hf + hb) < 1e-2] = 0.5
LUT = P.reshape(-1).astype(np.float32)

def pfg(I):
    idx = ((I[..., 0] >> 2).astype(np.int64) << 12) | ((I[..., 1] >> 2).astype(np.int64) << 6) | (I[..., 2] >> 2)
    return LUT[idx]

# ---- per-frame key
keys = {}
def key(i):
    if i in keys: return keys[i]
    a = ra(i); y0, y1, x0, x1 = head_box(a)
    I = cv2.GaussianBlur(V[i], (3, 3), 0)[y0:y1, x0:x1]
    k = pfg(I)
    k = np.clip((k - 0.25) / 0.5, 0, 1)                # sharpen the decision
    A = a[y0:y1, x0:x1]
    body = cv2.morphologyEx((A > 128).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    roi = cv2.dilate(body, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81)))
    k = k * roi
    # keep only key blobs connected to the person
    lab_n, lab = cv2.connectedComponents(((k > 0.5) | (A > 128)).astype(np.uint8))
    keep = np.isin(lab, np.unique(lab[A > 200]))
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8))
    k = k * keep
    k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    keys[i] = (k, (y0, y1, x0, x1))
    return keys[i]

def proc(i):
    a = ra(i).astype(np.float32) / 255; f = rf(i).astype(np.float32); I = V[i].astype(np.float32)
    acc = np.zeros_like(a); wsum = 0
    for j, w in ((i - 1, 0.25), (i, 0.5), (i + 1, 0.25)):   # light temporal smoothing of the key
        j = min(max(j, 0), N - 1); k, (y0, y1, x0, x1) = key(j)
        tmp = np.zeros_like(a); tmp[y0:y1, x0:x1] = k; acc += w * tmp; wsum += w
    k = cv2.GaussianBlur(acc / wsum, (0, 0), 1.0)
    an = np.maximum(a, k)
    # backdrop estimate: normalized blur of clearly-background pixels
    bgm = (an < 0.02).astype(np.float32)
    num = cv2.GaussianBlur(I * bgm[..., None], (0, 0), 12); den = cv2.GaussianBlur(bgm, (0, 0), 12)[..., None]
    Bg = num / np.maximum(den, 1e-3)
    Fu = np.clip((I - (1 - an[..., None]) * Bg) / np.maximum(an[..., None], 0.05), 0, 255)
    Fu[..., 1] = np.minimum(Fu[..., 1], np.maximum(Fu[..., 2], Fu[..., 0]) + 6)   # kill residual green spill
    w = np.clip((an - a) * 4, 0, 1)[..., None]
    fn = f * (1 - w) + Fu * w
    return (an * 255).round().astype(np.uint8), fn.round().astype(np.uint8)

if PREV:
    bgc = np.zeros_like(V[0], np.float32); bgc[:] = (200, 90, 20)
    tiles = []
    for i in PREV:
        an, fn = proc(i); a0 = ra(i).astype(np.float32)[..., None] / 255
        _, (y0, y1, x0, x1) = key(i)
        c0 = (rf(i) * a0 + bgc * (1 - a0)).astype(np.uint8)[y0:y1, x0:x1]
        a1 = an.astype(np.float32)[..., None] / 255
        c1 = (fn * a1 + bgc * (1 - a1)).astype(np.uint8)[y0:y1, x0:x1]
        t = np.vstack([cv2.resize(x, (280, 295)) for x in (V[i][y0:y1, x0:x1], c0, c1)])
        cv2.putText(t, str(i), (6, 22), 0, 0.7, (0, 0, 255), 2); tiles.append(t)
    cv2.imwrite(os.path.join(odir, "preview.jpg"), np.hstack(tiles)); sys.exit()

for i in range(N):
    an, fn = proc(i)
    cv2.imwrite(f"{odir}/a_{i:04d}.png", an); cv2.imwrite(f"{odir}/f_{i:04d}.png", fn)
    keys.pop(i - 2, None)
print("done", N)
