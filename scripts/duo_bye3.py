"""Farewell/info screen v3: Faris (heading + three glass boxes) -> Noura (heading + line), one animated backdrop,
dissolves both ways, seamless loop.  The QR card shows with Noura only: fixed at the bottom (never moves), it
fades in and out with her dissolves; each presenter's text is stacked above that card position.  Same compositing as duo_final.py.
duo_info.py <bg.png> <out.mp4> --a <vid> <rvm_dir> <ground.png> --b <vid> <rvm_dir> <ground.png>
            --qr <qr_matrix.npy> [--preview k,k] [--solo a|b] [--crf N]
--solo renders one presenter as its own seamless loop with the same layers, text and timing as in the duo: the
presenter's last D frames dissolve into its own first frame (text and boxes fade out there, as at the duo's
dissolve) and the backdrop animation completes its cycle over that loop.  For Noura (--solo b) the QR card is
on screen, fixed in place, for the whole loop."""
import sys, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bg_anim import BgAnim

bg_p, out = sys.argv[1], sys.argv[2]
def group(flag, n=3):
    i = sys.argv.index(flag); return sys.argv[i + 1:i + 1 + n]
preview = [int(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
SOLO = sys.argv[sys.argv.index("--solo") + 1] if "--solo" in sys.argv else None
CRF = sys.argv[sys.argv.index("--crf") + 1] if "--crf" in sys.argv else "15"
QR = np.load(group("--qr", 1)[0])
FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
BOLD, ROMAN = FD + "SST-Arabic-Bold.ttf", FD + "SST-Arabic-Roman.ttf"
W, H, FPS, D = 1080, 1920, 24, 20

BG0 = cv2.imread(bg_p).astype(np.float32)
yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
g = np.clip((yy - 920) / 560, 0, 1); g = g * g * (3 - 2 * g)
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

SAFE = 96                                                  # safe margin from the frame edges (px)
HEAD_SIZE, ITEM_SIZE = 78, 44
MOD, PAD, RAD = 7, 28, 24                                  # QR module size, quiet zone (4 modules), card corner
n = QR.shape[0]; CS = n * MOD + 2 * PAD
CARD_TOP = H - SAFE - CS                                   # fixed QR card: centred, bottom safe margin
CARD_C = (540, CARD_TOP + CS // 2)
BX0, BX1, BOX_H, BOX_GAP, BOX_R = SAFE, W - SAFE, 84, 14, 24
BOX_TOP = CARD_TOP - 48 - (3 * BOX_H + 2 * BOX_GAP)         # Faris: three boxes sit just above the card
HEAD_Y_A = BOX_TOP - 70
SUB_Y_B = CARD_TOP - 58                                    # Noura: subtitle just above the card, heading above it
HEAD_Y_B = SUB_Y_B - 82

def fit(text, font, size, maxw):
    while ar_w(text, font, size) > maxw: size -= 2
    return size

def icon_layer(cx, cy, r=17):
    """White check-mark in a thin ring (full-frame alpha)."""
    S = 4; L = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(L)
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], outline=255, width=int(2.4 * S))
    pts = [(cx - 7.5, cy + 0.5), (cx - 2.5, cy + 5.5), (cx + 7.5, cy - 5)]
    d.line([(x * S, y * S) for x, y in pts], fill=255, width=int(3.0 * S), joint="curve")
    return np.array(L.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255

def box_masks(y0):
    S = 2; L = Image.new("L", (W * S, H * S), 0); E = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(L).rounded_rectangle([BX0 * S, y0 * S, BX1 * S, (y0 + BOX_H) * S], BOX_R * S, fill=255)
    ImageDraw.Draw(E).rounded_rectangle([BX0 * S, y0 * S, BX1 * S, (y0 + BOX_H) * S], BOX_R * S, outline=255, width=int(1.6 * S))
    f = lambda im: np.array(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
    return f(L), f(E)

def faris_lines():
    head = "رحلتك المهنية مستمرة!"
    hs = fit(head, BOLD, HEAD_SIZE, BX1 - BX0)
    items = ["تابع طلباتك على جدارات.", "أكمل ملفك وسيرتك الذاتية.", "سجّل في برامج الصندوق المناسبة لك."]
    fs = min(fit(t, ROMAN, ITEM_SIZE, (BX1 - BX0) - 78 - 34) for t in items)
    L = [(text_layer(head, BOLD, hs, (540, HEAD_Y_A)), 0.6)]
    boxes = []
    for i, t in enumerate(items):
        y0 = BOX_TOP + i * (BOX_H + BOX_GAP); cy = y0 + BOX_H / 2
        ta, _, _ = text_layer(t, ROMAN, fs, (BX1 - 78, cy + 2), "rm")
        ta = np.maximum(ta, icon_layer(BX1 - 42, cy))
        fill, edge = box_masks(y0)
        boxes.append(dict(text=ta, fill=fill, edge=edge, start=1.4 + 0.45 * i))
    return L, boxes

def noura_lines():
    return [(text_layer("تجربتك تهمنا!", BOLD, HEAD_SIZE, (540, HEAD_Y_B)), 0.7),
            (text_layer("امسح الرمز وشاركنا رأيك", ROMAN, 44, (540, SUB_Y_B)), 1.3)]

# ---- QR card (white rounded card, dark navy modules), drawn at 2x then downsampled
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
def static_card():
    """Full-frame (rgb, alpha, shadow) of the fixed card: pixel-aligned, identical on every frame."""
    x0, y0 = CARD_C[0] - CS // 2, CARD_TOP
    rgb = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32)
    rgb[y0:y0 + CS, x0:x0 + CS] = CARD_RGB; a[y0:y0 + CS, x0:x0 + CS] = CARD_A
    sh = np.roll(cv2.GaussianBlur(a, (0, 0), 22), 14, axis=0) * 0.55
    return rgb, a, sh
CARD = static_card()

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

FL, BOXES = faris_lines()
NAVY = np.array([72, 44, 18], np.float32)                 # BGR, deep navy for the glass boxes
if SOLO:
    PS = Person(*group("--" + SOLO), FL if SOLO == "a" else noura_lines()); T = PS.N; K0 = 0
else:
    PA = Person(*group("--a"), FL); PB = Person(*group("--b"), noura_lines())
    K0 = PA.N - D
    T = K0 + PB.N
P = T / FPS
anim = BgAnim(bg_p)
def ramp(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)

def boxes(frame, t, fade):
    """Faris: frosted navy boxes slide up, staggered; returns (frame, box-text alpha)."""
    tbox = np.zeros((H, W), np.float32); blur = None
    for bx in BOXES:
        u = (t - bx["start"]) / 0.6
        if u <= 0: continue
        e = 1 - (1 - min(1.0, u)) ** 3; vis = e * fade; dy = int(round(26 * (1 - e)))
        fill = np.roll(bx["fill"], dy, axis=0) * vis; edge = np.roll(bx["edge"], dy, axis=0) * vis
        if blur is None: blur = cv2.GaussianBlur(frame, (0, 0), 14)
        glass = blur * 0.45 + NAVY * 0.55
        frame = frame * (1 - fill[..., None]) + glass * fill[..., None]
        frame = frame * (1 - 0.38 * edge[..., None]) + 255 * 0.38 * edge[..., None]
        tbox = np.maximum(tbox, np.roll(bx["text"], dy, axis=0) * vis)
    return frame, tbox

def finish(frame, a, tbox, k):
    """Titles with their shadow, box text with a tight shadow, then grain."""
    if a.max() > 0:
        sh = np.clip(np.maximum(cv2.GaussianBlur(cv2.dilate(a, np.ones((11, 11), np.uint8)), (0, 0), 22) * 0.5,
                                np.roll(cv2.GaussianBlur(a, (0, 0), 4), 6, axis=0) * 0.6), 0, 1)
        frame = frame * (1 - sh[..., None]); frame = frame * (1 - a[..., None]) + 255 * a[..., None]
    if tbox.max() > 0:                                     # text inside the boxes: only a tight soft shadow
        sh = np.roll(cv2.GaussianBlur(tbox, (0, 0), 2.0), 2, axis=0) * 0.45
        frame = frame * (1 - sh[..., None]); frame = frame * (1 - tbox[..., None]) + 255 * tbox[..., None]
    rng = np.random.default_rng(300 + k)
    return frame + cv2.GaussianBlur(rng.normal(0, 1.8, (H, W)).astype(np.float32), (0, 0), 0.5)[..., None]

def card(frame, vis):
    rgb, ca_, csh = CARD; ca_ = ca_ * vis; csh = csh * vis    # on top of the grain: modules stay clean
    frame = frame * (1 - csh[..., None]); return frame * (1 - ca_[..., None]) + rgb * ca_[..., None]

def render_solo(k):
    t = k / FPS
    bg = anim.frame(t, P)
    w_end = ramp((k - (T - D)) / D)
    frame = PS.layer(k, bg)
    if w_end > 0: frame = frame * (1 - w_end) + PS.layer(0, bg) * w_end
    frame = frame * GRAD
    tbox = np.zeros((H, W), np.float32)
    if SOLO == "a":
        a = PS.text(t) * (1 - w_end)
        frame, tbox = boxes(frame, t, 1 - w_end)
    else:
        a = PS.text(t - 0.35) * (1 - w_end)                # B's text clock runs 0.35 s behind its clip, as in the duo
    frame = finish(frame, a, tbox, k)
    if SOLO == "b": frame = card(frame, 1.0)               # QR card: on screen and fixed for the whole loop
    return np.clip(frame, 0, 255).astype(np.uint8)

def render(k):
    if SOLO: return render_solo(k)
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
    tbox = np.zeros((H, W), np.float32)
    if k < PA.N and (1 - wB) > 0: frame, tbox = boxes(frame, t, 1 - wB)
    vis_b = wB * (1 - wA_end)
    tb = PB.text(tb_clock) * vis_b if k >= K0 else np.zeros((H, W), np.float32)
    frame = finish(frame, np.maximum(ta, tb), tbox, k)
    if k >= K0 and vis_b > 0: frame = card(frame, vis_b)  # QR card: Noura only, fixed in place, fades with her
    return np.clip(frame, 0, 255).astype(np.uint8)

if preview:
    for k in preview: cv2.imwrite(f"{out}_k{k}.png", render(k))
    print("T", T, "P", round(P, 2), "B starts", K0); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", CRF, "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for k in range(T): enc.stdin.write(render(k).tobytes())
enc.stdin.close(); enc.wait()
print("frames", T, "duration", round(P, 2))
