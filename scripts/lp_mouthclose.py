"""Close the mouth (talking -> gentle closed smile) in every frame of a clip with LivePortrait,
keeping each frame's own head pose, eyes and expression; only the lower face is replaced.

lp_mouthclose.py <video.mp4> <track.json> <ref_img> <ref_lm.npy> <out_dir> [--frames a,b]
"""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lp_core as L

vid, trk, ref_img, ref_lm, out = sys.argv[1:6]
only = [int(v) for v in sys.argv[sys.argv.index("--frames") + 1].split(",")] if "--frames" in sys.argv else None
os.makedirs(out, exist_ok=True)
ZOOM = 0.8
LIP = [6, 12, 14, 17, 19, 20]
CLOSE = float(os.environ.get("CLOSE", "1.0"))

def crop(img, lm):
    M = L.align(L.five_points(np.asarray(lm)), 512, ZOOM)
    c = np.clip(cv2.warpAffine(img, M, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255).astype(np.uint8)
    return c, M

# closed-smile lip expression from the reference photo
r_img = cv2.imread(ref_img)
rc, _ = crop(r_img, np.load(ref_lm))
exp_ref = L.motion(rc)["exp"]

track = json.load(open(trk))["frames"]
cap = cv2.VideoCapture(vid); frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
H, W = frames[0].shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def lower_face_mask(lm):
    p = np.asarray(lm)
    nose, chin = p[1], p[152]
    fw = np.linalg.norm(p[234] - p[454])
    cx = (p[61][0] + p[291][0]) / 2
    cy = (nose[1] + chin[1]) / 2 + 4
    rx, ry = fw * 0.40, (chin[1] - nose[1]) * 0.58 + 6
    m = ((((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), 4)[..., None]

def process(k):
    f = frames[k]; lm = track[k]
    c, M = crop(f, lm)
    feat = L.features(c); m = L.motion(c)
    R = L.rot(m["pitch"], m["yaw"], m["roll"])
    x_s = L.keypoints(m["kp"], R, m["exp"], m["scale"], m["t"])
    exp_d = m["exp"].copy(); exp_d[:, LIP] = m["exp"][:, LIP] + CLOSE * (exp_ref[:, LIP] - m["exp"][:, LIP])
    x_d = L.keypoints(m["kp"], R, exp_d, m["scale"], m["t"])
    g = L.generate(feat, x_s, x_d)
    back = np.clip(cv2.warpAffine(g, cv2.invertAffineTransform(M), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255)
    mk = lower_face_mask(lm)
    base = f.astype(np.float32)
    ring = (mk[..., 0] > 0.15) & (mk[..., 0] < 0.6)
    if ring.sum() > 30: back = back + (base[ring].mean(0) - back[ring].mean(0))   # match tone at the seam
    return np.clip(back * mk + base * (1 - mk), 0, 255).astype(np.uint8)

ks = only if only is not None else range(len(frames))
for k in ks:
    cv2.imwrite(f"{out}/f_{k:04d}.png", process(k))
print("wrote", len(list(ks)))
