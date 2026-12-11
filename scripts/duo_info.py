"""Silent info screen: Faris (heading + bullet list) -> Noura (heading + line + QR card), one animated
backdrop, dissolves both ways, seamless loop.  Same compositing as duo_final.py.
duo_info.py <bg.png> <out.mp4> --a <vid> <rvm_dir> <ground.png> --b <vid> <rvm_dir> <ground.png>
            --qr <qr_matrix.npy> [--preview k,k]"""
import sys, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bg_anim import BgAnim

bg_p, out = sys.argv[1], sys.argv[2]
def group(flag, n=3):
    i = sys.argv.index(flag); return sys.argv[i + 1:i + 1 + n]
preview = [int(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
QR = np.load(group("--qr", 1)[0])
FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
BOLD, ROMAN = FD + "SST-Arabic-Bold.ttf", FD + "SST-Arabic-Roman.ttf"
W, H, FPS, D = 1080, 1920, 24, 20

BG0 = cv2.imread(bg_p).astype(np.float32)
yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
g = np.clip((yy - 1000) / 560, 0, 1); g = g * g * (3 - 2 * g)
GRAD = (1 - 0.58 * g)[..., None]
xx = np.arange(W, dtype=np.float32)[None, :]

def ar_w(text, font, size): return ImageFont.truetype(font, size).getlength(text, direction="rtl", language="ar")

def text_layer(text, font, size, xy, anchor="mm", bullet=None):
    """Full-frame alpha of one line (+ optional round bullet at (bx, by, r)); returns (alpha, x0, x1)."""
    S = 2                                                  # supersample for crisp edges
    L = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(L)
    d.text((xy[0] * S, xy[1] * S), text, font=ImageFont.truetype(font, size * S), fill=255, anchor=anchor,
           direction="rtl", language="ar")
    if bullet:
        bx, by, r = bullet; d.ellipse([(bx - r) * S, (by - r) * S, (bx + r) * S, (by + r) * S], fill=255)
    a = np.array(L.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    xs = np.where(a.max(0) > 0.02)[0]
    return a, xs.min(), xs.max()

def faris_lines():
    big, fs = 130, 58
    heads = ["رحلتك المهنية", "مستمرة!"]
    items = ["تابع طلباتك على جدارات.", "أكمل ملفك وسيرتك الذاتية.", "سجّل في برامج الصندوق المناسبة لك."]
    bw = max(max(ar_w(t, ROMAN, fs) for t in items) + 44, max(ar_w(t, BOLD, big) for t in heads))
    xr = round(540 + bw / 2)                               # one right edge for heading + list; group centred
    L = [(text_layer(heads[0], BOLD, big, (xr + 4, 1112), "rm"), 0.7),
         (text_layer(heads[1], BOLD, big, (xr + 4, 1250), "rm"), 1.2)]
    for i, t in enumerate(items):
        y = 1385 + 86 * i
        L.append((text_layer(t, ROMAN, fs, (xr - 44, y), "rm", bullet=(xr - 12, y + 3, 9)), 2.0 + 0.55 * i))
    return L

def noura_lines():
    return [(text_layer("تجربتك تهمنا!", BOLD, 130, (540, 1128)), 0.7),
            (text_layer("امسح الرمز وشاركنا رأيك", ROMAN, 64, (540, 1250)), 1.3)]

# ---- QR card (white rounded card, dark navy modules), drawn at 2x then downsampled
MOD, PAD, RAD = 10, 40, 34
n = QR.shape[0]; CS = n * MOD + 2 * PAD
def make_card():
    S = 2
    rgb = Image.new("RGB", (CS * S, CS * S), (255, 255, 255)); al = Image.new("L", (CS * S, CS * S), 0)
    ImageDraw.Draw(al).rounded_rectangle([0, 0, CS * S - 1, CS * S - 1], RAD * S, fill=255)
    d = ImageDraw.Draw(rgb)
    for i in range(n):
        for j in range(n):
            if QR[i, j]:
                x, y = (PAD + j * MOD) * S, (PAD + i * MOD) * S
                d.rectangle([x, y, x + MOD * S - 1, y + MOD * S - 1], fill=(14, 38, 56))
    rgb = np.array(rgb.resize((CS, CS), Image.NEAREST)).astype(np.float32)[..., ::-1]   # modules stay pixel-exact
    al = np.array(al.resize((CS, CS), Image.LANCZOS)).astype(np.float32) / 255
    return rgb, al
CARD_RGB, CARD_A = make_card()
CARD_C = (540, 1532)                                       # card centre on screen
CARD_T0, CARD_DUR = 1.9, 0.7

def card_layer(t):
    """Returns (rgb, alpha, shadow) full-frame for card at time t (Noura clock), or None."""
    u = (t - CARD_T0) / CARD_DUR
    if u <= 0: return None
    u = min(1.0, u); e = 1 - (1 - u) ** 3
    s = 0.94 + 0.06 * e; dy = 34 * (1 - e)
    M = np.float32([[s, 0, CARD_C[0] - s * CS / 2], [0, s, CARD_C[1] + dy - s * CS / 2]])
    flags = cv2.INTER_NEAREST if u >= 1 else cv2.INTER_LINEAR
    rgb = cv2.warpAffine(CARD_RGB, M, (W, H), flags=flags, borderValue=(0, 0, 0))
    a = cv2.warpAffine(CARD_A, M, (W, H), flags=cv2.INTER_LINEAR) * e
    sh = np.roll(cv2.GaussianBlur(a, (0, 0), 22), 14, axis=0) * 0.55
    return rgb, a, sh

class Person:
    def __init__(self, vid, rdir, ground, lines):
        st = cv2.imread(ground.replace("_ground.png", "_alpha.png"), 0).astype(np.float32) / 255
        self.feet = st * np.clip((yy - 1640) / 120, 0, 1)
        cap = cv2.VideoCapture(vid); self.F = []
        while True:
            ok, f = cap.read()
            if not ok: break
            self.F.append(f)
        self.N = len(self.F); self.rdir = rdir
        gr = cv2.imread(ground).astype(np.float32)
        self.R = np.clip(gr / np.maximum(BG0, 1.0), 0, 1.6)
        self.lines = lines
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
            hc = np.where((a[top:top + 150] > 0.5).any(0))[0]
            if len(hc):
                xs_ = np.arange(w_, dtype=np.float32)[None, :]
                reg = reg * np.clip(np.minimum(xs_ - (hc.min() - 120), (hc.max() + 120) - xs_) / 30, 0, 1)
            nf = f"{self.rdir}/n_{i:04d}.png"                # optional: no hole fill on a moving arm/hand
            if os.path.exists(nf): reg = reg * (1 - cv2.imread(nf, 0).astype(np.float32) / 255)
            a = np.maximum(a, cv2.GaussianBlur(filled, (0, 0), 1.2) * reg)
        fg = cv2.imread(f"{self.rdir}/f_{i:04d}.png").astype(np.float32)
        f = self.F[i].astype(np.float32)
        w = np.clip((a - 0.85) / 0.14, 0, 1)[..., None]
        person = f * w + fg * (1 - w)
        return person * a[..., None] + bg * self.R * (1 - a[..., None])
    def text(self, t):
        A = np.zeros((H, W), np.float32)
        for (a, x0, x1), s in self.lines:
            u = (t - s) / 0.9
            if u <= 0: continue
            u = 1 - (1 - min(1.0, u)) ** 2
            edge = x1 - u * (x1 - x0 + 60)                 # reveal right -> left (reading direction)
            A = np.maximum(A, a * np.clip((xx - edge) / 50.0, 0, 1))
        return A

PA = Person(*group("--a"), faris_lines()); PB = Person(*group("--b"), noura_lines())
K0 = PA.N - D
T = K0 + PB.N
P = T / FPS
anim = BgAnim(bg_p)
def ramp(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)

def render(k):
    t = k / FPS
    bg = anim.frame(t, P)
    wB = ramp((k - K0) / D)
    wA_end = ramp((k - (T - D)) / D)
    ia = k if k < PA.N else 0
    if wB < 1 or wA_end > 0: ca = PA.layer(ia if wA_end == 0 else 0, bg)
    if wB > 0: cb = PB.layer(k - K0, bg)
    if wB <= 0: frame = ca
    elif wA_end > 0: frame = cb * (1 - wA_end) + ca * wA_end
    elif wB < 1: frame = ca * (1 - wB) + cb * wB
    else: frame = cb
    frame = frame * GRAD
    tb_clock = (k - K0) / FPS - 0.35
    ta = PA.text(t) * (1 - wB) if k < PA.N else np.zeros((H, W), np.float32)
    vis_b = wB * (1 - wA_end)
    tb = PB.text(tb_clock) * vis_b if k >= K0 else np.zeros((H, W), np.float32)
    a = np.maximum(ta, tb)
    if a.max() > 0:
        sh = np.clip(np.maximum(cv2.GaussianBlur(cv2.dilate(a, np.ones((11, 11), np.uint8)), (0, 0), 22) * 0.5,
                                np.roll(cv2.GaussianBlur(a, (0, 0), 4), 6, axis=0) * 0.6), 0, 1)
        frame = frame * (1 - sh[..., None]); frame = frame * (1 - a[..., None]) + 255 * a[..., None]
    rng = np.random.default_rng(300 + k)
    frame = frame + cv2.GaussianBlur(rng.normal(0, 1.8, (H, W)).astype(np.float32), (0, 0), 0.5)[..., None]
    if k >= K0 and vis_b > 0:                              # QR card goes on top of the grain: modules stay clean
        c = card_layer(tb_clock)
        if c is not None:
            rgb, ca_, csh = c; ca_ = ca_ * vis_b; csh = csh * vis_b
            frame = frame * (1 - csh[..., None]); frame = frame * (1 - ca_[..., None]) + rgb * ca_[..., None]
    return np.clip(frame, 0, 255).astype(np.uint8)

if preview:
    for k in preview: cv2.imwrite(f"{out}_k{k}.png", render(k))
    print("T", T, "P", round(P, 2), "B starts", K0); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for k in range(T): enc.stdin.write(render(k).tobytes())
enc.stdin.close(); enc.wait()
print("frames", T, "duration", round(P, 2))
