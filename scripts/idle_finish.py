"""Seamless silent idle loop + title in the brand font.
Timeline: frames 0..N-1 then back N-2..1 (palindrome -> loops seamlessly). Adds breathing / standing sway (periodic),
gentle camera drift (periodic), fine grain, and the title that rises in at the start and fades out before the loop.
idle_finish.py <frames_dir> <person_alpha.png> <out_noaudio.mp4> [--notext] [--preview k,k]"""
import sys, glob, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

fdir, alpha_path, out = sys.argv[1:4]
NOTEXT = "--notext" in sys.argv
preview = [int(v) for v in sys.argv[sys.argv.index("--preview") + 1].split(",")] if "--preview" in sys.argv else None
FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
files = sorted(glob.glob(f"{fdir}/f_*.png"))
N = len(files)
timeline = list(range(N)) + list(range(N - 2, 0, -1))
T = len(timeline); FPS = 25

f0 = cv2.imread(files[0]); H, W = f0.shape[:2]
A = cv2.resize(cv2.imread(alpha_path, 0).astype(np.float32) / 255, (W, H))
ys = np.where(A.max(1) > 0.5)[0]; top, bottom = ys.min(), ys.max()
Ab = cv2.GaussianBlur(A, (0, 0), 14)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
sway_prof = (np.clip((bottom - yy) / (bottom - top), 0, 1) ** 1.3) * Ab
sh_y = top + 0.17 * (bottom - top)
breath_prof = np.clip(1 - np.clip((yy - sh_y) / (0.35 * (bottom - top)), 0, 1), 0, 1) * Ab
S = 1080 / W; OH = round(H * S); OT = (OH - 1920) // 2

# ---------- title layer (RGBA, 1080x1920) ----------
def title_layer():
    L = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    f1 = ImageFont.truetype(FD + "SST-Arabic-Bold.ttf", 92)
    f2 = ImageFont.truetype(FD + "SST-Arabic-Roman.ttf", 54)
    kw = dict(anchor="mm", direction="rtl", language="ar")
    d.text((540, 76), "يا هلا فيك", font=f1, fill=(255, 255, 255, 255), **kw)
    d.text((540, 152), "في لقاءات القصيم", font=f2, fill=(255, 255, 255, 255), **kw)
    a = np.array(L)[..., 3].astype(np.float32) / 255
    # soft dark halo for legibility over the bright light, plus a tight drop shadow
    halo = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 16) * 0.42
    drop = np.roll(cv2.GaussianBlur(a, (0, 0), 3), 4, axis=0) * 0.55
    shadow = np.clip(np.maximum(halo, drop), 0, 1)
    return a, shadow
TA, TS = title_layer()

def title_alpha(k):
    t = k / FPS; dur = T / FPS
    if t < 0.3: return 0.0, 1.0
    if t < 1.2:
        u = (t - 0.3) / 0.9; e = 1 - (1 - u) ** 3
        return e, 1 - e
    if t > dur - 1.0: return max(0.0, (dur - t) / 0.8), 0.0
    return 1.0, 0.0

def render(k):
    img = cv2.imread(files[timeline[k]]).astype(np.float32)
    ph = 2 * np.pi * k / T
    dx = 1.6 * np.sin(2 * ph) + 0.4 * np.sin(6 * ph + 0.7)          # periodic in T -> seamless loop
    br = 1.5 * (0.5 - 0.5 * np.cos(4 * ph))                          # 4 breaths per loop
    img = cv2.remap(img, (xx - dx * sway_prof).astype(np.float32), (yy + br * breath_prof).astype(np.float32),
                    cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    img = cv2.resize(img, (1080, OH), interpolation=cv2.INTER_AREA)[OT:OT + 1920]
    cdx = 1.0 * np.sin(3 * ph) + 0.5 * np.sin(7 * ph + 1.0)
    cdy = 0.8 * np.sin(2 * ph + 0.5) + 0.4 * np.sin(5 * ph + 2.0)
    M = cv2.getRotationMatrix2D((540, 900), 0.05 * np.sin(2 * ph), 1.015)
    M[0, 2] += cdx; M[1, 2] += cdy
    img = cv2.warpAffine(img, M, (1080, 1920), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    rng = np.random.default_rng(700 + k)
    img = img + cv2.GaussianBlur(rng.normal(0, 2.6, (1920, 1080)).astype(np.float32), (0, 0), 0.55)[..., None]
    if not NOTEXT:
        op, rise = title_alpha(k)
        if op > 0:
            sh = int(round(rise * 22))
            a = np.roll(TA, sh, axis=0) * op; s = np.roll(TS, sh, axis=0) * op
            img = img * (1 - s[..., None])
            img = img * (1 - a[..., None]) + 255 * a[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)

if preview:
    for k in preview: cv2.imwrite(f"{out}_k{k}.png", render(k))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for k in range(T): enc.stdin.write(render(k).tobytes())
enc.stdin.close(); enc.wait()
print("frames", T, "duration", T / FPS)
