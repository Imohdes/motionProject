"""Lock a generated clip's background to its first frame (static camera): the person (RVM matte) is kept from every
frame, everything else comes from a clean plate built from frame 0 (+ temporal median where frame 0 was occluded).
bg_lock.py <in.mp4> <rvm_dir> <out.mp4> [--preview k,k]"""
import sys, glob, subprocess
import numpy as np, cv2

src, rdir, out = sys.argv[1:4]
preview = [int(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
cap = cv2.VideoCapture(src); FPS = cap.get(cv2.CAP_PROP_FPS) or 24; F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
N = len(F); H, W = F[0].shape[:2]
A = [cv2.imread(f"{rdir}/a_{i:04d}.png", 0).astype(np.float32) / 255 for i in range(N)]
FG = [cv2.imread(f"{rdir}/f_{i:04d}.png") for i in range(N)]

# ---- clean plate: frame 0, with the area hidden behind the person at frame 0 filled from its own surroundings ----
occ0 = cv2.dilate((A[0] > 0.01).astype(np.uint8), np.ones((19, 19), np.uint8)) > 0
f0 = F[0].astype(np.float32); valid = (~occ0).astype(np.float32)
plate = f0.copy(); todo = occ0.copy()
for sigma in (3, 6, 12, 24, 48, 96, 192):          # push-pull: smallest neighbourhood that has background pixels
    num = cv2.GaussianBlur(f0 * valid[..., None], (0, 0), sigma); den = cv2.GaussianBlur(valid, (0, 0), sigma)
    ok = todo & (den > 0.08)
    plate[ok] = num[ok] / den[ok][:, None]
    todo &= ~ok
fm = cv2.GaussianBlur(occ0.astype(np.float32), (0, 0), 8)[..., None]
plate = f0 * (1 - fm) + cv2.GaussianBlur(plate, (0, 0), 4) * fm
cv2.imwrite(out + "_plate.png", np.clip(plate, 0, 255).astype(np.uint8))

def comp(i):
    a = A[i]
    w = np.clip((a - 0.85) / 0.14, 0, 1)[..., None]
    person = F[i].astype(np.float32) * w + FG[i].astype(np.float32) * (1 - w)   # de-spilled colour at the edges
    a3 = a[..., None]
    return np.clip(person * a3 + plate * (1 - a3), 0, 255).astype(np.uint8)

if preview:
    for i in preview: cv2.imwrite(f"{out}_k{i}.png", comp(i))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "10", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for i in range(N): enc.stdin.write(comp(i).tobytes())
enc.stdin.close(); enc.wait()
print("frames", N, "fps", FPS)
