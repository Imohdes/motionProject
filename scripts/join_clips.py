"""Join clip A (gesture, ends on pose P) with clip B (starts on pose P, returns to rest) and their mattes.
A is cut shortly after it settles on P (closest frames to B's first frame), then cross-faded into B.
join_clips.py A.mp4 A_rvm B.mp4 B_rvm out.mp4 out_rvm [--hold 12] [--xf 8] [--cut N] [--boff N]
--cut forces the cut frame in A; --boff skips the first N frames of B."""
import sys, os
import numpy as np, cv2

A_p, A_r, B_p, B_r, out, out_r = sys.argv[1:7]
HOLD = int(sys.argv[sys.argv.index("--hold") + 1]) if "--hold" in sys.argv else 12
XF = int(sys.argv[sys.argv.index("--xf") + 1]) if "--xf" in sys.argv else 8
CUT = int(sys.argv[sys.argv.index("--cut") + 1]) if "--cut" in sys.argv else None
BOFF = int(sys.argv[sys.argv.index("--boff") + 1]) if "--boff" in sys.argv else 0
os.makedirs(out_r, exist_ok=True)
def frames(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr, c.get(cv2.CAP_PROP_FPS)
FA, fps = frames(A_p); FB, _ = frames(B_p)
ref = cv2.resize(FB[BOFF], (270, 480)).astype(np.float32)
d = np.array([np.abs(cv2.resize(f, (270, 480)).astype(np.float32) - ref)[60:330].mean() for f in FA])
thr = d.min() + 0.35 * (np.median(d) - d.min())
settle = int(np.argmax(d < thr))                    # first frame that is already close to pose P
J = CUT if CUT is not None else min(settle + HOLD, len(FA) - XF - 1)
print("settle frame", settle, "cut at", J, "diff at cut", d[J].round(2), "min diff", d.min().round(2))
seq = []                                             # (frame, alpha, fgr)
def rd(rdir, i): return cv2.imread(f"{rdir}/a_{i:04d}.png", 0), cv2.imread(f"{rdir}/f_{i:04d}.png")
for i in range(J): a, g = rd(A_r, i); seq.append((FA[i], a, g))
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def flow(x, y):                                      # x(p) ~ y(p + F(p)), computed at half res
    g = lambda im: cv2.cvtColor(cv2.resize(im, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    f = dis.calc(g(x), g(y), None)
    return cv2.resize(f, (x.shape[1], x.shape[0])) * 2
for k in range(XF):                                  # flow-guided morph: no double hand / shemagh ghost
    w = (k + 1) / (XF + 1); w = w * w * (3 - 2 * w)
    fa, fb = FA[J + k], FB[BOFF + k]
    a1, g1 = rd(A_r, J + k); a2, g2 = rd(B_r, BOFF + k)
    Hh, Ww = fa.shape[:2]; gx, gy = np.meshgrid(np.arange(Ww, dtype=np.float32), np.arange(Hh, dtype=np.float32))
    F_ab, F_ba = flow(fa, fb), flow(fb, fa)
    mA = (gx + w * F_ba[..., 0], gy + w * F_ba[..., 1]); mB = (gx + (1 - w) * F_ab[..., 0], gy + (1 - w) * F_ab[..., 1])
    wa = lambda im: cv2.remap(im, mA[0], mA[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    wb = lambda im: cv2.remap(im, mB[0], mB[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    mix = lambda x, y: np.clip(wa(x) * (1 - w) + wb(y) * w, 0, 255).astype(np.uint8)
    seq.append((mix(fa, fb), mix(a1, a2), mix(g1, g2)))
for i in range(BOFF + XF, len(FB)): a, g = rd(B_r, i); seq.append((FB[i], a, g))
H, W = FA[0].shape[:2]
vw = cv2.VideoWriter(out + ".tmp.avi", cv2.VideoWriter_fourcc(*"FFV1"), fps, (W, H))
for i, (f, a, g) in enumerate(seq):
    vw.write(f); cv2.imwrite(f"{out_r}/a_{i:04d}.png", a); cv2.imwrite(f"{out_r}/f_{i:04d}.png", g)
vw.release()
os.system(f'ffmpeg -v error -y -i "{out}.tmp.avi" -c:v libx264 -crf 8 -pix_fmt yuv420p "{out}" && rm "{out}.tmp.avi"')
print("frames", len(seq), "duration", round(len(seq) / fps, 2))
