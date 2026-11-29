"""Finish a generated presenter clip: palindrome loop, bottom gradient, brand title typed in right-to-left.
kling_finish.py <in.mp4> <out.mp4> [--notext] [--trim_end seconds] [--preview t1,t2]"""
import sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
NOTEXT = "--notext" in sys.argv
TRIM = float(sys.argv[sys.argv.index("--trim_end") + 1]) if "--trim_end" in sys.argv else 0.0
preview = [float(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
W, H = 1080, 1920

cap = cv2.VideoCapture(src); FPS = cap.get(cv2.CAP_PROP_FPS) or 24
F = []
while True:
    ok, f = cap.read()
    if not ok: break
    if f.shape[1] != W or f.shape[0] != H:
        s = max(W / f.shape[1], H / f.shape[0])
        f = cv2.resize(f, (round(f.shape[1] * s), round(f.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
        y0 = (f.shape[0] - H) // 2; x0 = (f.shape[1] - W) // 2
        f = f[y0:y0 + H, x0:x0 + W]
    F.append(f)
if TRIM > 0: F = F[:len(F) - int(round(TRIM * FPS))]
N = len(F)
NOLOOP = "--noloop" in sys.argv
timeline = list(range(N)) if NOLOOP else list(range(N)) + list(range(N - 2, 0, -1))
T = len(timeline)

yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
g = np.clip((yy - 1060) / 520, 0, 1); g = g * g * (3 - 2 * g)
GRAD = (1 - 0.58 * g)[..., None]

def line_layer(text, size, y, max_w=940):
    while size > 30:
        ft = ImageFont.truetype(FD + "SST-Arabic-Bold.ttf", size)
        if ft.getlength(text, direction="rtl", language="ar") <= max_w: break
        size -= 2
    L = Image.new("L", (W, H), 0); d = ImageDraw.Draw(L)
    d.text((540, y), text, font=ft, fill=255, anchor="mm", direction="rtl", language="ar")
    print("line", text, "size", size)
    a = np.array(L).astype(np.float32) / 255
    xs = np.where(a.max(0) > 0)[0]
    return a, xs.min(), xs.max()
L1 = sys.argv[sys.argv.index("--l1") + 1] if "--l1" in sys.argv else "يا هلا فيك"
L2 = sys.argv[sys.argv.index("--l2") + 1] if "--l2" in sys.argv else "في لقاءات القصيم"
LINES = [line_layer(L1, 150, 1330), line_layer(L2, 78, 1480)]
STARTS, DUR = [0.6, 1.35], 0.9                    # seconds: type-in start per line, sweep duration
xx = np.arange(W, dtype=np.float32)[None, :]

def text_alpha(t):
    dur_all = T / FPS
    fade = 1.0 if (NOLOOP or t < dur_all - 0.8) else max(0.0, (dur_all - t) / 0.6)
    A = np.zeros((H, W), np.float32)
    for (a, x0, x1), s in zip(LINES, STARTS):
        u = (t - s) / DUR
        if u <= 0: continue
        u = min(1.0, u); u = 1 - (1 - u) ** 2
        edge = x1 - u * (x1 - x0 + 60)                       # reveal sweeps right -> left (Arabic reading order)
        m = np.clip((xx - edge) / 50.0, 0, 1)
        A = np.maximum(A, a * m)
    return A * fade

def render(k):
    f = F[timeline[k]].astype(np.float32) * GRAD
    if not NOTEXT:
        a = text_alpha(k / FPS)
        if a.max() > 0:
            sh = np.clip(np.maximum(cv2.GaussianBlur(cv2.dilate(a, np.ones((11, 11), np.uint8)), (0, 0), 22) * 0.5,
                                    np.roll(cv2.GaussianBlur(a, (0, 0), 4), 6, axis=0) * 0.6), 0, 1)
            f = f * (1 - sh[..., None]); f = f * (1 - a[..., None]) + 255 * a[..., None]
    return np.clip(f, 0, 255).astype(np.uint8)

if preview:
    for t in preview: cv2.imwrite(f"{out}_t{t}.png", render(min(T - 1, int(t * FPS))))
    print("fps", FPS, "src frames", N, "loop", T / FPS, "s"); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for k in range(T): enc.stdin.write(render(k).tobytes())
enc.stdin.close(); enc.wait()
print("fps", FPS, "frames", T, "duration", round(T / FPS, 2))
