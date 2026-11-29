"""Silent idle portrait: gentle head motion (from a driving clip, smoothed & damped) + real blinks; the mouth and
the rest of the expression stay exactly as in the photo (no lip movement at all).

lp_idle.py <source.png> <source_lm.npy> <drv.mp4> <drv_track.json> <blink.mp4> <blink_track.json> <blink_closed_idx> <blink_open_idx>
           <out_dir> <n_frames> <blink_frames comma-sep> [--frames a,b]
"""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lp_core as L

(src_p, src_lm, drv_p, drv_t, blk_p, blk_t, blk_c, blk_o, out, nfr, blinks) = sys.argv[1:12]
blk_c, blk_o, NF = int(blk_c), int(blk_o), int(nfr)
BLINKS = [int(v) for v in blinks.split(",")]
only = [int(v) for v in sys.argv[sys.argv.index("--frames") + 1].split(",")] if "--frames" in sys.argv else None
os.makedirs(out, exist_ok=True)
ZOOM, ROT_GAIN, T_GAIN = 0.8, 0.45, 0.3
EYE = [11, 13, 15, 16, 18]

def read(p):
    c = cv2.VideoCapture(p); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(f)
    return fr

def crop(img, lm):
    M = L.align(L.five_points(np.asarray(lm)), 512, ZOOM)
    return np.clip(cv2.warpAffine(img, M, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255).astype(np.uint8), M

# ---- source ----
img = cv2.imread(src_p).astype(np.float32); H, W = img.shape[:2]
cs, Ms = crop(img, np.load(src_lm))
feat = L.features(cs); ms = L.motion(cs)
Rs = L.rot(ms["pitch"], ms["yaw"], ms["roll"])
x_s = L.keypoints(ms["kp"], Rs, ms["exp"], ms["scale"], ms["t"])
Minv = cv2.invertAffineTransform(Ms)
m = np.zeros((512, 512), np.float32); m[34:478, 34:478] = 1
mask_full = cv2.warpAffine(cv2.GaussianBlur(m, (0, 0), 16), Minv, (W, H))[..., None]

# ---- blink delta (eye keypoints only) from a real blink ----
bf, bt = read(blk_p), json.load(open(blk_t))["frames"]
e_closed = L.motion(crop(bf[blk_c], bt[blk_c])[0])["exp"]
e_open = L.motion(crop(bf[blk_o], bt[blk_o])[0])["exp"]
blink = np.zeros_like(ms["exp"]); blink[:, EYE] = (e_closed - e_open)[:, EYE] * float(os.environ.get("BLINK_GAIN", "1.0"))
prof = np.zeros(NF, np.float32)
shape = [0.35, 0.8, 1.0, 1.0, 0.75, 0.45, 0.2, 0.05]          # quick close, slightly slower open
for b in BLINKS:
    for i, v in enumerate(shape):
        if 0 <= b + i < NF: prof[b + i] = max(prof[b + i], v)

# ---- head pose from the driving clip: relative to its median, heavily smoothed, damped ----
df, dt = read(drv_p), json.load(open(drv_t))["frames"]
D = [L.motion(crop(df[k], dt[k])[0]) for k in range(min(NF, len(df)))]
pose = np.array([[d["pitch"], d["yaw"], d["roll"]] for d in D]); tt = np.array([d["t"][0] for d in D])
def gsmooth(a, sigma):
    r = int(3 * sigma); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.pad(a, [(r, r)] + [(0, 0)] * (a.ndim - 1), mode="reflect")
    return np.stack([np.tensordot(k, pad[j:j + 2 * r + 1], axes=(0, 0)) for j in range(len(a))])
pose = gsmooth(pose, 4.0); tt = gsmooth(tt, 4.0)
pose -= np.median(pose, 0); tt -= np.median(tt, 0)

def frame(k):
    dp = pose[k] * ROT_GAIN
    R = L.rot(ms["pitch"] + dp[0], ms["yaw"] + dp[1], ms["roll"] + dp[2])
    t = ms["t"] + tt[k][None] * T_GAIN
    x_pose = L.keypoints(ms["kp"], R, ms["exp"], ms["scale"], t)
    x_d = L.stitch(x_s, x_pose) + ms["scale"][..., None] * blink * prof[k]
    g = L.generate(feat, x_s, x_d)
    back = np.clip(cv2.warpAffine(g, Minv, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255)
    return np.clip(back * mask_full + img * (1 - mask_full), 0, 255).astype(np.uint8)

ks = only if only is not None else range(NF)
for k in ks: cv2.imwrite(f"{out}/f_{k:04d}.png", frame(k))
print("wrote", len(list(ks)), "pose range deg", (np.abs(pose).max(0) * ROT_GAIN).round(2).tolist())
