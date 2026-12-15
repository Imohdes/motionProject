"""Remove a stretch of a clip (e.g. extra waving) and bridge the cut with a flow-guided morph.

cut_morph.py <in.mp4> <out.mp4> <i> <j> [--xf 6]

Frames i and j look alike (same point of the wave). The output plays up to around i, morphs over
--xf frames into the matching frames around j, then plays on from there. The flow-guided morph
moves the hand between the two poses instead of cross-fading two hands.
"""
import sys, os, subprocess
import numpy as np, cv2

src, out, i, j = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
XF = int(sys.argv[sys.argv.index("--xf") + 1]) if "--xf" in sys.argv else 6
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS); F = []
while True:
    ok, f = cap.read()
    if not ok: break
    F.append(f)
i0, j0 = i - XF // 2, j - XF // 2
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def flow(x, y):
    g = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    return cv2.resize(dis.calc(g(x), g(y), None), (x.shape[1], x.shape[0])) * 2
seq = F[:i0]
H, W = F[0].shape[:2]
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
for k in range(XF):
    w = (k + 1) / (XF + 1); w = w * w * (3 - 2 * w)
    fa, fb = F[i0 + k], F[j0 + k]
    F_ab, F_ba = flow(fa, fb), flow(fb, fa)
    A = cv2.remap(fa, gx + w * F_ba[..., 0], gy + w * F_ba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    B = cv2.remap(fb, gx + (1 - w) * F_ab[..., 0], gy + (1 - w) * F_ab[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    seq.append(np.clip(A.astype(np.float32) * (1 - w) + B.astype(np.float32) * w, 0, 255).astype(np.uint8))
seq += F[j0 + XF:]
fdir = out + "_frames"; os.makedirs(fdir, exist_ok=True)
for n, f in enumerate(seq): cv2.imwrite(f"{fdir}/f_{n:04d}.png", f)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/f_%04d.png", "-c:v", "libx264",
                "-crf", "8", "-pix_fmt", "yuv420p", out], check=True)
print("wrote", out, len(seq), "frames (cut", j0 - i0, ")")
