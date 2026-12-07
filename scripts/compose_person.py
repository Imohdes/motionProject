"""Place a transparent full-body cut-out on a vertical backdrop with scene-matched light:
grade toward the set, two-colour rim light from the backdrop, light wrap, glossy floor, contact shadow, soft reflection.
compose_person.py <bg.png> <person_rgba> <out.png> [--height 1600] [--feet 1852] [--xoff 0] [--layers out_prefix]
With --layers it also writes <prefix>_alpha.png (person matte in frame) and <prefix>_ground.png (bg+floor+shadow, no person)."""
import sys
import numpy as np, cv2
from PIL import Image

bg_p, fg_p, out = sys.argv[1:4]
def arg(n, d): return type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
TH, FEET, XOFF = arg("--height", 1600), arg("--feet", 1852), arg("--xoff", 0)
W, H = 1080, 1920
bg = cv2.cvtColor(np.array(Image.open(bg_p).convert("RGB")), cv2.COLOR_RGB2BGR).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# glossy dark floor: the lower part falls off toward a deep navy
floor = ss(FEET - 180, H, yy)[..., None]
ground = bg * (1 - 0.55 * floor) + np.array([40, 22, 6], np.float32) * 0.55 * floor * 0.35

# ---- person ----
im = np.array(Image.open(fg_p).convert("RGBA")).astype(np.float32)
a = im[..., 3] / 255; ys, xs = np.where(a > 0.5)
im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
s = TH / im.shape[0]
im = cv2.resize(im, (round(im.shape[1] * s), TH), interpolation=cv2.INTER_AREA)
ph, pw = im.shape[:2]
x0 = (W - pw) // 2 + XOFF; y0 = FEET - ph
P = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32)
sx0, sy0 = max(0, -x0), max(0, -y0); dx0, dy0 = max(0, x0), max(0, y0)
cw, chh = min(pw - sx0, W - dx0), min(ph - sy0, H - dy0)
P[dy0:dy0 + chh, dx0:dx0 + cw] = im[sy0:sy0 + chh, sx0:sx0 + cw, 2::-1]
A[dy0:dy0 + chh, dx0:dx0 + cw] = im[sy0:sy0 + chh, sx0:sx0 + cw, 3] / 255
# clean the cut-out edge: choke the matte and replace fringe colour (white studio spill) with interior colour
A = np.clip((A - 0.18) / 0.82, 0, 1)
A = cv2.GaussianBlur(cv2.erode(A, np.ones((3, 3), np.uint8)), (0, 0), 0.7)
inner = (cv2.erode((A > 0.98).astype(np.uint8), np.ones((5, 5), np.uint8))).astype(np.float32)
num = cv2.GaussianBlur(P * inner[..., None], (0, 0), 4); den = cv2.GaussianBlur(inner, (0, 0), 4)[..., None]
fill = num / np.maximum(den, 1e-4)
edge = (1 - inner)[..., None] * (den > 0.02)
P = P * (1 - edge) + fill * edge
A3 = A[..., None]

# grade: studio-white cut-out -> slightly darker, set-tinted, top-down falloff (spot on the upper body)
bgb = cv2.GaussianBlur(bg, (0, 0), 60)
P = P * 0.9 * (1 - 0.18 * ss(500, 1850, yy))[..., None]
lum = P.mean(2, keepdims=True)
P = P * 0.93 + bgb * 0.07 * (lum / 255)
# highlight roll-off for white cloth
L = P.mean(2, keepdims=True); knee = 185.0
P = P * (np.where(L > knee, knee + (L - knee) * 0.6, L) / np.maximum(L, 1))

# rim lights picked from the backdrop on each side
As = cv2.GaussianBlur(A, (0, 0), 2.5)
gy, gx = np.gradient(As); gn = np.sqrt(gx ** 2 + gy ** 2) + 1e-6
nx, ny = -gx / gn, -gy / gn
band = cv2.GaussianBlur(np.clip(A - cv2.erode(A, np.ones((7, 7), np.uint8)), 0, 1), (0, 0), 1.6) ** 1.6
env = cv2.GaussianBlur(bg, (0, 0), 30)
env = env / np.maximum(env.max(2, keepdims=True), 1) * 255          # saturated backdrop colour at each pixel
rim = band[..., None] * env * (0.38 * np.clip(np.abs(nx), 0, 1) + 0.22 * np.clip(-ny, 0, 1))[..., None]
P = P + rim * (1 - 0.7 * ss(165, 220, P.mean(2, keepdims=True)))
# light wrap
wrap = cv2.GaussianBlur(np.clip(A - cv2.erode(A, np.ones((13, 13), np.uint8)), 0, 1), (0, 0), 4)[..., None] * 0.12
P = P * (1 - wrap) + bgb * wrap

# contact shadow + soft reflection on the glossy floor
col = A > 0.5; has = col.any(0)
bottom = np.where(has, H - 1 - np.argmax(col[::-1], 0), -1)
line = np.zeros((H, W), np.float32)
for x in np.where(has)[0]:
    yb = bottom[x]
    if yb > FEET - 60: line[max(yb - 3, 0):min(yb + 5, H), x] = 1
tight = np.clip(cv2.GaussianBlur(line, (0, 0), 5) * 1.8, 0, 1)
soft = np.clip(cv2.GaussianBlur(cv2.dilate(line, np.ones((17, 17), np.uint8)), (0, 0), 22) * 1.4, 0, 1)
pxs = np.where(has)[0]; pcx = (pxs.min() + pxs.max()) / 2; pwid = pxs.max() - pxs.min()
wide = cv2.GaussianBlur(np.clip(1 - (((xx - pcx) / (pwid * 0.6)) ** 2 + ((yy - FEET + 10) / 45) ** 2), 0, 1), (0, 0), 20)
sh = np.clip(0.8 * tight + 0.5 * soft + 0.45 * wide, 0, 0.92)
ground = ground * (1 - sh[..., None])
refl_h = 160
rp = np.flipud(P[FEET - refl_h:FEET]); ra = np.flipud(A[FEET - refl_h:FEET])
fade = (1 - np.linspace(0, 1, refl_h)) ** 2 * 0.16
ra = cv2.GaussianBlur(ra * fade[:, None], (0, 0), 3); rp = cv2.GaussianBlur(rp, (0, 0), 4)
hh = min(refl_h, H - FEET)
ground[FEET:FEET + hh] = ground[FEET:FEET + hh] * (1 - ra[:hh, :, None]) + rp[:hh] * ra[:hh, :, None]

comp = P * A3 + ground * (1 - A3)
Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)[..., ::-1]).save(out)
if "--layers" in sys.argv:
    pre = sys.argv[sys.argv.index("--layers") + 1]
    cv2.imwrite(pre + "_alpha.png", (A * 255).astype(np.uint8))
    cv2.imwrite(pre + "_ground.png", np.clip(ground, 0, 255).astype(np.uint8))
print("person box", dx0, dy0, cw, chh)
