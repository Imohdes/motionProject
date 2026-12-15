"""Retime a person clip and limit the shemagh-fix matte to the head area, away from a moving arm.

retime_arm.py <video> <rvm_raw> <rvm_fix> <out.mp4> <out_rvm> --idx "0-75,76,78,81,84,87,89-152,..." [--rest 0]

--idx   source frames to keep, in output order ("a-b" is an inclusive range; a > b plays backwards).
--rest  a frame with the arms at rest. Pixels that are person in frame k but not in the rest
        frame are the moving arm/hand. The fix's additions are faded out there, so the
        colour key doesn't leave a light rim around a raised hand. Elsewhere the fixed
        matte (solid shemagh) is kept.
"""
import sys, os, subprocess
import cv2, numpy as np

vid, raw, fix, out, odir = sys.argv[1:6]
spec = sys.argv[sys.argv.index("--idx") + 1]
rest = int(sys.argv[sys.argv.index("--rest") + 1]) if "--rest" in sys.argv else 0

idx = []
for part in spec.split(","):
    if "-" in part:
        a, b = map(int, part.split("-")); idx += list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
    else:
        idx.append(int(part))

cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS); F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
assert max(idx) < len(F), (max(idx), len(F))

def rd(d, p, k, flag=cv2.IMREAD_UNCHANGED): return cv2.imread(f"{d}/{p}_{k:04d}.png", flag)

rest_a = rd(raw, "a", rest, 0) > 128
rest_d = cv2.dilate(rest_a.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0
K15 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
K31 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))

os.makedirs(odir, exist_ok=True); fdir = out + "_frames"; os.makedirs(fdir, exist_ok=True)
moved = []
for j, k in enumerate(idx):
    ar = rd(raw, "a", k, 0).astype(np.float32); af = rd(fix, "a", k, 0).astype(np.float32)
    fr = rd(raw, "f", k).astype(np.float32); ff = rd(fix, "f", k).astype(np.float32)
    arm = ((ar > 128) & ~rest_d).astype(np.uint8)
    arm = cv2.morphologyEx(arm, cv2.MORPH_OPEN, K15)
    n, lab, st, _ = cv2.connectedComponentsWithStats(arm)
    keep = np.zeros_like(arm)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 1500: keep[lab == i] = 1
    m = cv2.GaussianBlur(cv2.dilate(keep, K31).astype(np.float32), (0, 0), 6)
    m = np.clip(m * 1.5, 0, 1)                                # 1 on/around the moving arm
    a = af + (ar - af) * m
    f = ff + (fr - ff) * m[..., None]
    # Around the arm, edge colours come from the solid interior of the arm/hand, not RVM's green-white fringe.
    src = F[k].astype(np.float32)
    w = cv2.erode((a > 245).astype(np.uint8), K15).astype(np.float32)
    est = np.zeros_like(src); den = np.zeros_like(w)
    for sg in (3, 8, 20):                                   # fill near edges first, then further out
        num = cv2.GaussianBlur(src * w[..., None], (0, 0), sg); dd = cv2.GaussianBlur(w, (0, 0), sg)
        take = (den < 1e-3) & (dd > 1e-3)
        est[take] = num[take] / dd[take, None]; den[take] = dd[take]
    est[den < 1e-3] = f[den < 1e-3]
    g = np.minimum(est[..., 1], np.maximum(est[..., 0], est[..., 2]) + 6); est[..., 1] = g
    f = f + (est - f) * m[..., None]
    cv2.imwrite(f"{odir}/a_{j:04d}.png", np.clip(a + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(f"{odir}/f_{j:04d}.png", np.clip(f + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(f"{odir}/n_{j:04d}.png", np.clip(m * 255 + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(f"{fdir}/f_{j:04d}.png", F[k])
    moved.append(int(keep.sum()))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/f_%04d.png", "-c:v", "libx264",
                "-crf", "8", "-pix_fmt", "yuv420p", out], check=True)
print("wrote", out, len(idx), "frames; arm px per frame (max)", max(moved))
