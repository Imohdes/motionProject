"""Add a light, constant closed-mouth smile to every frame of a clip with LivePortrait, keeping each frame's
own head pose, eyes and motion; only the lower face (mouth + cheeks) is replaced.
lp_smile.py <video.mp4> <track.json> <out.mp4> [--amount 0.7] [--preview k,k,... out.jpg]
The smile offsets are LivePortrait's own expression-editing 'smile' slider directions."""
import sys, os, json, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lp_core as L

vid, trk, out = sys.argv[1:4]
AMT = float(sys.argv[sys.argv.index("--amount") + 1]) if "--amount" in sys.argv else 0.7
PREV = None
if "--preview" in sys.argv:
    i = sys.argv.index("--preview"); PREV = ([int(v) for v in sys.argv[i + 1].split(",")], sys.argv[i + 2])
ZOOM = 0.8

LIPOPEN = float(os.environ.get("LIPOPEN", "1.0"))        # scales the lower-lip drop (kp 17): <1 keeps lips closed
def smile_delta(amount):
    d = np.zeros((1, 21, 3), np.float32)
    d[0, 20, 1] += amount * -0.01
    d[0, 14, 1] += amount * -0.02
    d[0, 17, 1] += amount * 0.0065 * LIPOPEN
    d[0, 17, 2] += amount * 0.003 * LIPOPEN
    d[0, 13, 1] += amount * -0.00275
    d[0, 16, 1] += amount * -0.00275
    d[0, 3, 1] += amount * -0.0035
    d[0, 7, 1] += amount * -0.0035
    return d
DELTA = smile_delta(AMT)
# SKIP="a-b,c-d": no smile on those frames (e.g. a hand in front of the face), 4-frame fades around them
SKIP = [tuple(int(v) for v in r.split("-")) for r in os.environ.get("SKIP", "").split(",") if r]
def weight(k):
    d = min([0 if a <= k <= b else min(abs(k - a), abs(k - b)) for a, b in SKIP] or [99])
    return float(np.clip(d / 4.0, 0, 1))

track = json.load(open(trk))["frames"]
cap = cv2.VideoCapture(vid); fps = cap.get(cv2.CAP_PROP_FPS); frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
H, W = frames[0].shape[:2]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# smooth the landmark track a little so the paste-back region does not jitter
LM = np.array(track, np.float32)
LMs = LM.copy()
for k in range(len(LM)):
    a, b = max(0, k - 2), min(len(LM), k + 3); LMs[k] = LM[a:b].mean(0)

def crop(img, lm):
    M = L.align(L.five_points(lm), 512, ZOOM)
    c = np.clip(cv2.warpAffine(img, M, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255).astype(np.uint8)
    return c, M

def face_mask(p):
    """Soft mask over mouth, cheeks and chin (below the eyes), in frame coords."""
    nose, chin = p[1], p[152]
    fw = np.linalg.norm(p[234] - p[454])
    cx = (p[61][0] + p[291][0]) / 2
    top = (p[1][1] + (p[159][1] + p[386][1]) / 2) / 2          # between eyes and nose tip
    cy = (top + chin[1]) / 2 + 2
    rx, ry = fw * 0.46, (chin[1] - top) * 0.56 + 4
    m = ((((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), max(2.0, fw * 0.035))[..., None]

def process(k):
    f = frames[k]; lm = LMs[k]
    if weight(k) == 0: return f.copy()
    c, M = crop(f, lm)
    feat = L.features(c); m = L.motion(c)
    R = L.rot(m["pitch"], m["yaw"], m["roll"])
    x_s = L.keypoints(m["kp"], R, m["exp"], m["scale"], m["t"])
    x_d = L.keypoints(m["kp"], R, m["exp"] + DELTA * weight(k), m["scale"], m["t"])
    g = L.generate(feat, x_s, x_d)
    g0 = L.generate(feat, x_s, x_s)                          # same frame, no edit: cancels generator colour/blur bias
    diff = g - g0
    back = cv2.warpAffine(diff, cv2.invertAffineTransform(M), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    mk = face_mask(lm)
    return np.clip(f.astype(np.float32) + back * mk, 0, 255).astype(np.uint8)

if PREV:
    ks, path = PREV; tiles = []
    for k in ks:
        p = LMs[k]; x0, y0 = int(p[:, 0].min()) - 30, int(p[:, 1].min()) - 30; x1, y1 = int(p[:, 0].max()) + 30, int(p[:, 1].max()) + 30
        a = cv2.resize(frames[k][y0:y1, x0:x1], (260, 300)); b = cv2.resize(process(k)[y0:y1, x0:x1], (260, 300))
        cv2.putText(a, f"{k} orig", (4, 18), 0, 0.55, (0, 0, 255), 2); cv2.putText(b, f"smile {AMT}", (4, 18), 0, 0.55, (0, 0, 255), 2)
        tiles.append(np.vstack([a, b]))
    cv2.imwrite(path, np.hstack(tiles)); sys.exit()

fdir = out.rsplit(".", 1)[0] + "_frames"; os.makedirs(fdir, exist_ok=True)   # resumable: finished frames are kept
for k in range(len(frames)):
    fp = f"{fdir}/f_{k:04d}.png"
    if os.path.exists(fp): continue
    cv2.imwrite(fp + ".tmp.png", process(k)); os.replace(fp + ".tmp.png", fp)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{fdir}/f_%04d.png", "-c:v", "libx264", "-crf", "8",
                "-pix_fmt", "yuv420p", out], check=True)
print("wrote", out, len(frames))
