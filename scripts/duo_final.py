"""Two presenters, one after the other, over one continuously animated backdrop; seamless loop.
duo_final.py <bg.png> <out.mp4>
   --a <kling.mp4> <rvm_dir> <ground.png> "<line1>" "<line2>"
   --b <kling.mp4> <rvm_dir> <ground.png> "<line1>" "<line2>"
   [--preview k,k] [--solo a|b] [--crf N]
--solo renders one presenter as its own seamless loop: same layers, text and timing as in the duo; the
presenter's last D frames dissolve into its own first frame (text fades out there, as at the duo's dissolve) and
the backdrop animation completes its cycle over that loop.
"""
import sys, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bg_anim import BgAnim

bg_p, out = sys.argv[1], sys.argv[2]
def group(flag):
    i = sys.argv.index(flag); return sys.argv[i + 1:i + 6]
preview = [int(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
SOLO = sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else None
CRF = sys.argv[sys.argv.index("--crf") + 1] if "--crf" in sys.argv else "15"
FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
W, H, FPS, D = 1080, 1920, 24, 20

BG0 = cv2.imread(bg_p).astype(np.float32)
yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
g = np.clip((yy - 1060) / 520, 0, 1); g = g * g * (3 - 2 * g)
GRAD = (1 - 0.55 * g)[..., None]
xx = np.arange(W, dtype=np.float32)[None, :]

def line_layer(text, size, y, max_w=940):
    while size > 30:
        ft = ImageFont.truetype(FD + "SST-Arabic-Bold.ttf", size)
        if ft.getlength(text, direction="rtl", language="ar") <= max_w: break
        size -= 2
    L = Image.new("L", (W, H), 0)
    ImageDraw.Draw(L).text((540, y), text, font=ft, fill=255, anchor="mm", direction="rtl", language="ar")
    a = np.array(L).astype(np.float32) / 255; xs = np.where(a.max(0) > 0)[0]
    return a, xs.min(), xs.max()

class Person:
    def __init__(self, vid, rdir, ground, l1, l2):
        st = cv2.imread(ground.replace("_ground.png", "_alpha.png"), 0).astype(np.float32) / 255
        yy_ = np.mgrid[0:H, 0:W][0].astype(np.float32)
        self.feet = st * np.clip((yy_ - 1640) / 120, 0, 1)          # static matte for hem + shoes (they don't move)
        cap = cv2.VideoCapture(vid); self.F = []
        while True:
            ok, f = cap.read()
            if not ok: break
            self.F.append(f)
        self.N = len(self.F); self.rdir = rdir
        gr = cv2.imread(ground).astype(np.float32)
        self.R = np.clip(gr / np.maximum(BG0, 1.0), 0, 1.6)            # floor / shadow / reflection as a transfer ratio
        bigs = l1.split("|")
        size = 150
        for t_ in bigs:                                  # one common size for all big lines (fits the longest)
            while size > 40 and ImageFont.truetype(FD + "SST-Arabic-Bold.ttf", size).getlength(t_, direction="rtl", language="ar") > 940: size -= 2
        ys_ = [1330 - 158 * (len(bigs) - 1 - i) for i in range(len(bigs))]
        self.lines = [line_layer(t_, size, y_) for t_, y_ in zip(bigs, ys_)] + [line_layer(l2, 78, 1480)]
        self.starts = [0.7 + 0.6 * i for i in range(len(self.lines))]
    def layer(self, i, bg):
        i = int(np.clip(i, 0, self.N - 1))
        a = cv2.imread(f"{self.rdir}/a_{i:04d}.png", 0).astype(np.float32) / 255
        a = np.maximum(a, self.feet)
        rows = np.where(a.max(1) > 0.5)[0]
        if len(rows):
            top = rows.min(); lim = top + 520
            bn = (a > 0.4).astype(np.uint8)
            cl = cv2.morphologyEx(bn, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
            ff = cl.copy(); h_, w_ = ff.shape; m_ = np.zeros((h_ + 2, w_ + 2), np.uint8)
            cv2.floodFill(ff, m_, (0, 0), 2); filled = ((ff != 2)).astype(np.float32)
            reg = np.clip((lim - np.arange(h_, dtype=np.float32)) / 60, 0, 1)[:, None]
            hc = np.where((a[top:top + 150] > 0.5).any(0))[0]               # head columns -> keep fill near the headwear
            if len(hc):
                xs_ = np.arange(w_, dtype=np.float32)[None, :]
                colm = np.clip(np.minimum(xs_ - (hc.min() - 120), (hc.max() + 120) - xs_) / 30, 0, 1)
                reg = reg * colm
            a = np.maximum(a, cv2.GaussianBlur(filled, (0, 0), 1.2) * reg)
        fg = cv2.imread(f"{self.rdir}/f_{i:04d}.png").astype(np.float32)
        f = self.F[i].astype(np.float32)
        w = np.clip((a - 0.85) / 0.14, 0, 1)[..., None]
        person = f * w + fg * (1 - w)
        return person * a[..., None] + bg * self.R * (1 - a[..., None])
    def text(self, t):
        A = np.zeros((H, W), np.float32)
        for (a, x0, x1), s in zip(self.lines, self.starts):
            u = (t - s) / 0.9
            if u <= 0: continue
            u = 1 - (1 - min(1.0, u)) ** 2
            edge = x1 - u * (x1 - x0 + 60)
            A = np.maximum(A, a * np.clip((xx - edge) / 50.0, 0, 1))
        return A

if SOLO:
    PS = Person(*group("--" + SOLO)); T = PS.N; K0 = 0
    TOFF = 0.35 if SOLO == "b" else 0.0           # B's text clock runs 0.35 s behind its clip, as in the duo
else:
    PA, PB = Person(*group("--a")), Person(*group("--b"))
    K0 = PA.N - D                 # B starts here (dissolve A -> B)
    T = K0 + PB.N                 # last D frames dissolve B -> A(frame 0) for the loop
P = T / FPS
anim = BgAnim(bg_p)
def ramp(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)

def render_solo(k):
    t = k / FPS
    bg = anim.frame(t, P)
    w_end = ramp((k - (T - D)) / D)
    frame = PS.layer(k, bg)
    if w_end > 0: frame = frame * (1 - w_end) + PS.layer(0, bg) * w_end
    return finish(frame * GRAD, PS.text(t - TOFF) * (1 - w_end), k)

def finish(frame, a, k):
    if isinstance(a, np.ndarray) and a.max() > 0:
        sh = np.clip(np.maximum(cv2.GaussianBlur(cv2.dilate(a, np.ones((11, 11), np.uint8)), (0, 0), 22) * 0.5,
                                np.roll(cv2.GaussianBlur(a, (0, 0), 4), 6, axis=0) * 0.6), 0, 1)
        frame = frame * (1 - sh[..., None]); frame = frame * (1 - a[..., None]) + 255 * a[..., None]
    rng = np.random.default_rng(300 + k)
    frame = frame + cv2.GaussianBlur(rng.normal(0, 1.8, (H, W)).astype(np.float32), (0, 0), 0.5)[..., None]
    return np.clip(frame, 0, 255).astype(np.uint8)

def render(k):
    if SOLO: return render_solo(k)
    t = k / FPS
    bg = anim.frame(t, P)
    wB = ramp((k - K0) / D)
    wA_end = ramp((k - (T - D)) / D)
    ia = k if k < PA.N else 0
    out = None
    if wB < 1 or wA_end > 0:
        ca = PA.layer(ia if wA_end == 0 else 0, bg)
    if wB > 0:
        cb = PB.layer(k - K0, bg)
    if wB <= 0: frame = ca
    elif wA_end > 0: frame = cb * (1 - wA_end) + ca * wA_end
    elif wB < 1: frame = ca * (1 - wB) + cb * wB
    else: frame = cb
    frame = frame * GRAD
    ta = PA.text(t) * (1 - wB) if k < PA.N else 0
    tb = PB.text((k - K0) / FPS - 0.35) * wB * (1 - wA_end) if k >= K0 else 0
    a = np.maximum(ta if isinstance(ta, np.ndarray) else 0, tb if isinstance(tb, np.ndarray) else 0)
    return finish(frame, a, k)

if preview:
    for k in preview: cv2.imwrite(f"{out}_k{k}.png", render(k))
    print("T", T, "P", round(P, 2), "B starts", K0); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", CRF, "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for k in range(T): enc.stdin.write(render(k).tobytes())
enc.stdin.close(); enc.wait()
print("frames", T, "duration", round(P, 2))
