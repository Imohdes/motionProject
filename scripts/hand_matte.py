"""Re-matte a waving hand/arm against a clean backdrop plate (fixes ghosted / missing fingertips).

hand_matte.py <video> <rvm_in> <rvm_out> --roi x0,y0,x1,y1 [--min 12] [--sheet sheet.jpg]

The video's backdrop is static, so inside the ROI a clean plate P is the per-pixel median of the frames in which
that pixel is confidently backdrop (RVM alpha ~0, eroded).  Wherever P exists (pixels that are backdrop in at
least --min frames, i.e. everywhere the arm/hand ever swings), alpha comes from the difference |frame - P| instead
of RVM, and the foreground colour is un-premultiplied against P:  fg = (S - P (1 - a)) / a.  The compositor's
fg*a + bg*(1-a) then equals S + (bg - P)(1 - a): the old backdrop is swapped for the new one, fingers keep their
real colour and motion blur stays physically right.  n_ masks are extended over that zone so the compositor never
hole-fills between fingers.  Pixels that are never backdrop (the body behind the hand: thobe, shemagh) are forced
opaque with the frame's own colour, so fingers crossing them never turn see-through.  Everything else is copied
unchanged.
"""
import sys, os, shutil
import numpy as np, cv2

vid, rin, rout = sys.argv[1:4]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
X0, Y0, X1, Y1 = map(int, arg("--roi").split(","))
MINC = int(arg("--min", 4)); sheet = arg("--sheet")
T0, RAMP = 8.0, 40.0                                       # difference -> alpha ramp (grey levels)

cap = cv2.VideoCapture(vid); S = []
while True:
    ok, f = cap.read()
    if not ok: break
    S.append(f[Y0:Y1, X0:X1].copy())
S = np.stack(S); N = len(S)
A = np.stack([cv2.imread(f"{rin}/a_{i:04d}.png", 0)[Y0:Y1, X0:X1] for i in range(N)])
k21 = np.ones((21, 21), np.uint8)
bgm = np.stack([cv2.erode((a < 8).astype(np.uint8), k21) for a in A]).astype(bool)
cnt = bgm.sum(0)
P = np.zeros(S.shape[1:], np.float32)
for y in range(S.shape[1]):                                # row-wise masked median (memory friendly)
    row = np.where(bgm[:, y, :, None], S[:, y].astype(np.float32), np.nan)
    with np.errstate(all="ignore"): P[y] = np.nan_to_num(np.nanmedian(row, 0), nan=0)
valid = (cnt >= MINC).astype(np.uint8)
valid = cv2.erode(valid, np.ones((5, 5), np.uint8))
h, w = valid.shape
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
border = np.clip(np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / 20.0, 0, 1)
Z = np.clip(cv2.GaussianBlur(valid.astype(np.float32), (0, 0), 3) * 1.6 - 0.3, 0, 1) * border
Z = Z * valid                                              # never use the difference where P is unknown
always = ((cnt == 0) & (np.median(A, 0) > 128)).astype(np.uint8)      # body that is never backdrop
Zp = cv2.GaussianBlur(cv2.erode(always, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.5)
print(f"{vid}: {N} frames, plate zone {Z.mean():.3f} of ROI")

os.makedirs(rout, exist_ok=True)
diag = []
for i in range(N):
    s = S[i].astype(np.float32)
    D = np.abs(s - P).max(-1)
    D = cv2.medianBlur(D.astype(np.uint8), 3).astype(np.float32)
    aD = np.clip((D - T0) / RAMP, 0, 1)
    aD = cv2.GaussianBlur(aD, (0, 0), 0.6)
    aD[aD < 0.04] = 0
    afull = cv2.imread(f"{rin}/a_{i:04d}.png", 0).astype(np.float32) / 255
    ffull = cv2.imread(f"{rin}/f_{i:04d}.png").astype(np.float32)
    nf = f"{rin}/n_{i:04d}.png"
    nfull = cv2.imread(nf, 0).astype(np.float32) / 255 if os.path.exists(nf) else np.zeros(afull.shape, np.float32)
    ar = afull[Y0:Y1, X0:X1]
    a = np.maximum(ar * (1 - Z) + aD * Z, Zp)
    fg = np.clip((s - P * (1 - aD[..., None])) / np.maximum(aD, 0.05)[..., None], 0, 255)
    fr = ffull[Y0:Y1, X0:X1]
    afull[Y0:Y1, X0:X1] = a
    fr = fr * (1 - Z[..., None]) + fg * Z[..., None]
    ffull[Y0:Y1, X0:X1] = fr * (1 - Zp[..., None]) + s * Zp[..., None]
    nfull[Y0:Y1, X0:X1] = np.maximum(nfull[Y0:Y1, X0:X1], Z)
    cv2.imwrite(f"{rout}/a_{i:04d}.png", np.clip(afull * 255 + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(f"{rout}/f_{i:04d}.png", np.clip(ffull + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(f"{rout}/n_{i:04d}.png", np.clip(nfull * 255 + 0.5, 0, 255).astype(np.uint8))
    if sheet: diag.append((ar, a))
for fn in os.listdir(rin):                                 # anything else (metadata) is carried over
    if not os.path.exists(f"{rout}/{fn}"): shutil.copy(f"{rin}/{fn}", f"{rout}/{fn}")
if sheet:
    ks = np.linspace(0, N - 1, 8).astype(int)
    tiles = [np.hstack([cv2.resize(diag[k][0], (160, 290)), cv2.resize(diag[k][1], (160, 290))]) for k in ks]
    cv2.imwrite(sheet, (np.hstack(tiles) * 255).astype(np.uint8))
print("wrote", rout)
