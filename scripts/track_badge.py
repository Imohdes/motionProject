"""Keep a crisp name badge on a moving person: track the badge area and re-draw the badge every frame.

track_badge.py <in.mp4> <badge_rgba_4x.png> <cx,cy,w,h,angle> <out.mp4> [--sheet sheet.jpg]

The box is where the badge sits in frame 0 (the clip's start keyframe, where the badge was placed
with make_badge.py). Each frame's affine motion of the badge area is found with ECC against frame 0,
smoothed over time, and the badge is warped onto the frame with that motion. Where something
covers the badge (the frame differs strongly from frame 0 after alignment), the overlay steps aside.
"""
import sys, os, subprocess
import numpy as np, cv2

src, bpath, box, out = sys.argv[1:5]
cx, cy, bw, bh, ang = [float(v) for v in box.split(",")]
OUT4 = 4

cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS); F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
N = len(F); H, W = F[0].shape[:2]

# template: the badge with a margin (holder edges give ECC something to lock on)
m = 14
x0, y0 = int(cx - max(bw, bh) / 2 - m), int(cy - max(bw, bh) / 2 - m)
x1, y1 = int(cx + max(bw, bh) / 2 + m), int(cy + max(bw, bh) / 2 + m)
g = lambda f: cv2.GaussianBlur(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.0)
T = g(F[0])[y0:y1, x0:x1]

# warp: template coords -> frame coords (start: pure translation to the template's place)
Ws = []; Wk = np.float32([[1, 0, x0], [0, 1, y0]]); cc = []
crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5)
for k in range(N):
    G = g(F[k])
    try:
        # ECC wants warp from template to image: image(W(x)) ~ template(x)
        c, Wn = cv2.findTransformECC(T, G, Wk.copy(), cv2.MOTION_AFFINE, crit, None, 1)
        if c > 0.55: Wk = Wn
        cc.append(c)
    except cv2.error:
        cc.append(-1)
    Ws.append(Wk.copy())
Ws = np.array(Ws)
# temporal smoothing of the six parameters (Gaussian, sigma 1.5 frames)
k1 = cv2.getGaussianKernel(9, 1.5).ravel()
pad = np.concatenate([Ws[:1].repeat(4, 0), Ws, Ws[-1:].repeat(4, 0)])
Wsm = np.stack([np.tensordot(k1, pad[i:i + 9], axes=(0, 0)) for i in range(N)])
print("ECC corr min %.3f median %.3f" % (min(cc), float(np.median(cc))))

# badge, rotated into frame-0 coordinates (same placement maths as make_badge.py)
B = cv2.imread(bpath, cv2.IMREAD_UNCHANGED).astype(np.float32)
p = 16 * OUT4
B = cv2.copyMakeBorder(B, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
Hb, Wb = B.shape[:2]
M0 = cv2.getRotationMatrix2D((Wb / 2, Hb / 2), -ang, 1.0 / OUT4)
M0[0, 2] += cx - Wb / 2; M0[1, 2] += cy - Hb / 2
A3 = lambda M: np.vstack([M, [0, 0, 1]])
W0inv = np.linalg.inv(A3(Wsm[0]))

ref = F[0].astype(np.float32)
fdir = out + "_frames"; os.makedirs(fdir, exist_ok=True)
sheet = []
for k in range(N):
    D = A3(Wsm[k]) @ W0inv                                # frame-0 coords -> frame-k coords
    Mk = (D @ A3(M0))[:2]
    lay = cv2.warpAffine(B, Mk, (W, H), flags=cv2.INTER_LINEAR)
    a = lay[..., 3] / 255
    f = F[k].astype(np.float32)
    # occlusion: compare this frame (pulled back to frame 0) with frame 0 inside the badge
    back = cv2.warpAffine(f, D[:2], (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    diff = np.abs(back - ref).mean(2)
    a0 = cv2.warpAffine(B[..., 3], M0, (W, H)) / 255
    occ = np.clip((cv2.GaussianBlur(diff, (0, 0), 2) - 45) / 30, 0, 1) * (a0 > 0.5)
    occ = cv2.warpAffine(occ, D[:2], (W, H))
    a = a * (1 - cv2.GaussianBlur(occ, (0, 0), 1.5))
    # follow the clip's own light on the badge area
    ys, xs = np.where(a > 0.5)
    if len(ys):
        cur = cv2.warpAffine(f, D[:2], (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
        sel = a0 > 0.5
        gain = np.clip((cur[sel].mean() + 1) / (ref[sel].mean() + 1), 0.88, 1.12)
    else:
        gain = 1.0
    o = f * (1 - a[..., None]) + lay[..., :3] * gain * a[..., None]
    o = o + np.random.default_rng(1000 + k).normal(0, 1.2, o.shape) * a[..., None]
    o = np.clip(o, 0, 255).astype(np.uint8)
    cv2.imwrite(f"{fdir}/f_{k:04d}.png", o)
    if "--sheet" in sys.argv and k % max(1, N // 8) == 0:
        c = o[int(cy) - 110:int(cy) + 90, int(cx) - 90:int(cx) + 90]
        sheet.append(cv2.resize(c, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/f_%04d.png", "-c:v", "libx264",
                "-crf", "8", "-pix_fmt", "yuv420p", out], check=True)
if sheet:
    cv2.imwrite(sys.argv[sys.argv.index("--sheet") + 1], np.hstack(sheet))
print("wrote", out, N)
