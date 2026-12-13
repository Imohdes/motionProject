#!/usr/bin/env python3
"""Motion-graphics compositor: animated text + glass cards over an (AI-animated) background.
usage: compose.py BG(.png|.mp4) OUT.mp4 [--frames 0,30,90] [--dur 12]
"""
import sys, json, math, subprocess, argparse
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30
ap = argparse.ArgumentParser()
ap.add_argument('bg'); ap.add_argument('out')
ap.add_argument('--frames', default=None)
ap.add_argument('--dur', type=float, default=12.0)
args = ap.parse_args()
N = int(round(args.dur * FPS))

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, t1): return clamp((t - t0) / (t1 - t0))
def ease_out_cubic(x): return 1 - (1 - x) ** 3
def ease_in_out(x): return 0.5 - 0.5 * math.cos(math.pi * x)
def ease_out_back(x, s=1.4):
    x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def ease_out_expo(x): return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)

# ---------------------------------------------------------------- layers
meta = json.load(open('layers.json'))
def load_alpha(name):
    a = cv2.imread(f'L_{name}.png', cv2.IMREAD_UNCHANGED)[:, :, 3].astype(np.float32) / 255.0
    return a

def scaled(a, s):
    h, w = a.shape
    return cv2.resize(a, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)

# Headline: keep relative placement, scale T_H, block centre x 787 -> 540, top y 866 -> HY
T_H, HY = 0.78, 871
def head_xy(name):
    x0, y0, x1, y1 = meta[name]
    return 540 + T_H * (x0 - 787), HY + T_H * (y0 - 866)

heads = {}
for n in ['h1', 'h2a', 'h2b']:
    a = scaled(load_alpha(n), T_H)
    x, y = head_xy(n)
    heads[n] = dict(a=a, x=x, y=y)

# Register text
REG = scaled(load_alpha('reg'), 0.74)

# Cards: split icon (right) / text (left)
splits = {'card_date': 201, 'card_time': 148, 'card_loc': 162}
T_C = 0.85
cards_content = {}
for n, sx in splits.items():
    a = load_alpha(n)
    txt = a.copy(); txt[:, sx:] = 0
    ico = a.copy(); ico[:, :sx] = 0
    cards_content[n] = dict(txt=scaled(txt, T_C), ico=scaled(ico, T_C), full_w=round(a.shape[1] * T_C),
                            split=round(sx * T_C))

# ---------------------------------------------------------------- geometry
PX0, PX1 = 70, 1010                # panel horizontal extent
BAR = dict(y0=1250, h=128, r=30)
CARD_Y0, CARD_H, GAP = 1396, 176, 16
CW = (PX1 - PX0 - 2 * GAP) / 3
CARDS = [  # right-to-left order (Arabic reading order)
    ('card_date', PX1 - CW, 3.45),
    ('card_time', PX0 + CW + GAP, 3.65),
    ('card_loc', PX0, 3.85),
]

# ---------------------------------------------------------------- helpers
def blend_white(out, a, x, y, gain=1.0, color=(255, 255, 255)):
    """composite solid colour with alpha map a at float position (x,y) on out (float32 HxWx3)."""
    h, w = a.shape
    ix, iy = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - ix, y - iy
    if fx or fy:
        M = np.float32([[1, 0, fx], [0, 1, fy]])
        a = cv2.warpAffine(a, M, (w + 1, h + 1), flags=cv2.INTER_LINEAR)
        h, w = a.shape
    xa, ya = max(ix, 0), max(iy, 0)
    xb, yb = min(ix + w, W), min(iy + h, H)
    if xb <= xa or yb <= ya: return
    sub = a[ya - iy:yb - iy, xa - ix:xb - ix] * gain
    sub = np.clip(sub, 0, 1)[..., None]
    reg = out[ya:yb, xa:xb]
    reg *= (1 - sub)
    reg += sub * np.array(color, np.float32)

def screen_add(out, g, x, y, color, strength):
    h, w = g.shape
    ix, iy = int(round(x)), int(round(y))
    xa, ya = max(ix, 0), max(iy, 0)
    xb, yb = min(ix + w, W), min(iy + h, H)
    if xb <= xa or yb <= ya: return
    sub = np.clip(g[ya - iy:yb - iy, xa - ix:xb - ix] * strength, 0, 1)[..., None]
    reg = out[ya:yb, xa:xb]
    reg[:] = 255 - (255 - reg) * (1 - sub * (np.array(color, np.float32) / 255.0))

def darken(out, g, x, y, strength):
    h, w = g.shape
    ix, iy = int(round(x)), int(round(y))
    xa, ya = max(ix, 0), max(iy, 0)
    xb, yb = min(ix + w, W), min(iy + h, H)
    if xb <= xa or yb <= ya: return
    sub = np.clip(g[ya - iy:yb - iy, xa - ix:xb - ix] * strength, 0, 1)[..., None]
    out[ya:yb, xa:xb] *= (1 - sub)

def pad_blur(a, sigma):
    p = int(sigma * 3)
    b = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT, 0)
    return cv2.GaussianBlur(b, (0, 0), sigma), p

def wipe_rtl(a, p, feather=80):
    """reveal from right to left. p in [0,1]."""
    h, w = a.shape
    edge = w - p * (w + feather)            # x position of the reveal edge
    xs = np.arange(w, dtype=np.float32)
    m = np.clip((xs - edge) / feather, 0, 1)
    return a * m[None, :], edge

def rrect_sdf(xx, yy, cx, cy, hw, hh, r):
    qx = np.abs(xx - cx) - (hw - r)
    qy = np.abs(yy - cy) - (hh - r)
    outside = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0)
    return outside + inside - r

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def glass(out, blurred, x0, y0, w, h, r, alpha, scale=1.0, tint=0.13, shine=None):
    """frosted glass rounded rect. alpha = overall opacity of the element."""
    if alpha <= 0.001: return
    cx, cy = x0 + w / 2, y0 + h / 2
    hw, hh = w / 2 * scale, h / 2 * scale
    pad = 60
    ya, yb = int(max(cy - hh - pad, 0)), int(min(cy + hh + pad, H))
    xa, xb = int(max(cx - hw - pad, 0)), int(min(cx + hw + pad, W))
    xx, yy = XX[ya:yb, xa:xb], YY[ya:yb, xa:xb]
    d = rrect_sdf(xx, yy, cx, cy, hw, hh, r * scale)
    m = np.clip(0.5 - d, 0, 1)
    reg = out[ya:yb, xa:xb]
    # soft shadow
    sh = np.clip(1 - np.maximum(rrect_sdf(xx, yy, cx, cy + 14, hw, hh, r * scale), 0) / 40, 0, 1) ** 2
    reg *= (1 - 0.16 * alpha * sh * (1 - m))[..., None]
    # backdrop blur + tint (top brighter)
    gy = np.clip((yy - (cy - hh)) / (2 * hh), 0, 1)
    tint_a = (tint + 0.10 * (1 - gy))
    glassc = blurred[ya:yb, xa:xb] * 1.04 + 6
    glassc = glassc * (1 - tint_a[..., None]) + 255 * tint_a[..., None]
    if shine is not None:      # moving diagonal shine band
        band = np.exp(-(((xx - cx) * 0.55 + (yy - cy) - shine) / 38.0) ** 2) * 0.22
        glassc = glassc * (1 - band[..., None]) + 255 * band[..., None]
    mm = (m * alpha)[..., None]
    reg[:] = reg * (1 - mm) + np.clip(glassc, 0, 255) * mm
    # rim light
    rim = np.clip(1 - np.abs(d + 1.0) / 1.2, 0, 1) * (0.55 - 0.35 * gy)
    rim = (rim * alpha)[..., None]
    reg[:] = reg * (1 - rim) + 255 * rim

# ---------------------------------------------------------------- particles
rng = np.random.default_rng(7)
NP = 85
P = dict(x=rng.uniform(0, W, NP), y=rng.uniform(0, H, NP), vy=rng.uniform(18, 55, NP),
         amp=rng.uniform(6, 26, NP), fr=rng.uniform(0.15, 0.5, NP), ph=rng.uniform(0, 6.28, NP),
         s=rng.choice([1.2, 1.8, 2.6, 3.6, 5.0], NP, p=[.3, .3, .2, .13, .07]),
         tw=rng.uniform(0.6, 1.6, NP), warm=rng.uniform(0, 1, NP))
sprites = {}
for s in set(P['s'].tolist()):
    k = int(s * 6) | 1
    g = np.zeros((k, k), np.float32); g[k // 2, k // 2] = 1
    g = cv2.GaussianBlur(g, (0, 0), s); g /= g.max()
    sprites[s] = g

def draw_particles(out, t, fade):
    for i in range(NP):
        y = (P['y'][i] - P['vy'][i] * t) % (H + 40) - 20
        x = P['x'][i] + P['amp'][i] * math.sin(P['fr'][i] * 6.28 * t + P['ph'][i])
        a = (0.35 + 0.35 * math.sin(P['tw'][i] * 6.28 * t + P['ph'][i] * 2)) * fade
        if a <= 0.02: continue
        warm = P['warm'][i]
        col = (255, 225 - 25 * warm, 170 - 60 * warm)
        g = sprites[P['s'][i]]
        screen_add(out, g, x - g.shape[1] / 2, y - g.shape[0] / 2, col, a)

# ---------------------------------------------------------------- precomputed glows/shadows
for n, hd in heads.items():
    hd['glow'], hd['gp'] = pad_blur(hd['a'], 14)
    hd['shadow'], hd['sp'] = pad_blur(hd['a'], 10)
REG_shadow, REG_sp = pad_blur(REG, 6)

# ---------------------------------------------------------------- background source
class BG:
    def __init__(self, path):
        self.still = None
        if path.endswith('.png') or path.endswith('.jpg'):
            im = cv2.imread(path)[:, :, ::-1]
            self.still = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
        else:
            self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf',
                                       f'scale={W}:{H}:flags=lanczos,framerate=fps={FPS}', '-f', 'rawvideo',
                                       '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            self.last = None
    def frame(self):
        if self.still is not None: return self.still.copy()
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32)
        return self.last.copy()

def bg_transform(img, t):
    # intro settle (1.10 -> 1.0) then slow push-in to 1.035, anchored around castle base
    p = ease_out_cubic(prog(t, 0, 1.6))
    s = 1.10 - 0.10 * p + 0.035 * ease_in_out(prog(t, 1.6, args.dur))
    ax, ay = 540, 930
    M = np.float32([[s, 0, ax - s * ax], [0, s, ay - s * ay]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

# ---------------------------------------------------------------- render one frame
def render(t, bgimg):
    out = bg_transform(bgimg, t)
    # intro: lift from darkness quickly
    fade_in = ease_out_cubic(prog(t, 0, 0.6))
    out *= (0.5 + 0.5 * fade_in)
    # intro light sweep (diagonal)
    sw = prog(t, 0.25, 1.5)
    if 0 < sw < 1:
        pos = -600 + sw * (W + H + 600)
        band = np.exp(-(((XX * 0.7 + YY * 0.5) - pos) / 180.0) ** 2) * 0.28 * math.sin(math.pi * sw)
        out[:] = 255 - (255 - out) * (1 - band[..., None] * np.array([0.85, 1.0, 0.95], np.float32))

    blurred = None
    # ---------------- glass panel (bar + cards)
    band_y0, band_y1 = BAR['y0'] - 80, CARD_Y0 + CARD_H + 100
    blurred = out.copy()
    blurred[band_y0:band_y1] = cv2.GaussianBlur(out[band_y0:band_y1], (0, 0), 22)

    # ambient float after entry
    def floaty(ph): return 3.0 * math.sin(2 * math.pi * 0.22 * t + ph)

    # shine passes over glass
    def shine_at(t0):
        p = prog(t, t0, t0 + 1.1)
        return None if p <= 0 or p >= 1 else -260 + p * 520

    shine = shine_at(5.4) or shine_at(9.6)

    # register bar
    pb = ease_out_cubic(prog(t, 2.55, 3.3))
    if pb > 0:
        dy = (1 - pb) * 70 + floaty(0.0) * prog(t, 3.3, 4.3)
        sc = 0.92 + 0.08 * ease_out_back(prog(t, 2.55, 3.3), 1.2)
        glass(out, blurred, PX0, BAR['y0'] + dy, PX1 - PX0, BAR['h'], BAR['r'], pb, sc, tint=0.12,
              shine=shine)
        pt = prog(t, 2.95, 3.9)
        if pt > 0:
            a, _ = wipe_rtl(REG, ease_in_out(pt), feather=120)
            rx = 540 - REG.shape[1] / 2
            ry = BAR['y0'] + dy + BAR['h'] / 2 - REG.shape[0] / 2 + 2
            darken(out, cv2.GaussianBlur(a, (0, 0), 5), rx, ry + 3, 0.18)
            blend_white(out, a, rx, ry)

    # cards
    for i, (name, cx0, t0) in enumerate(CARDS):
        p = prog(t, t0, t0 + 0.75)
        if p <= 0: continue
        e = ease_out_cubic(p)
        dy = (1 - e) * 90 + floaty(1.3 + i * 0.9) * prog(t, t0 + 0.75, t0 + 1.8)
        sc = 0.88 + 0.12 * ease_out_back(p, 1.6)
        glass(out, blurred, cx0, CARD_Y0 + dy, CW, CARD_H, 26, e, sc, tint=0.11, shine=shine)
        cc = cards_content[name]
        ox = cx0 + CW / 2 - cc['full_w'] / 2
        oy = CARD_Y0 + dy + CARD_H / 2 - cc['txt'].shape[0] / 2
        # icon pop
        pi = prog(t, t0 + 0.25, t0 + 0.85)
        if pi > 0:
            s = 0.4 + 0.6 * ease_out_back(pi, 2.2)
            ico = cc['ico']
            h, w = ico.shape
            # scale icon about its own centre (icon occupies x>=split)
            icx = cc['split'] + (w - cc['split']) / 2; icy = h / 2
            M = np.float32([[s, 0, icx - s * icx], [0, s, icy - s * icy]])
            ia = cv2.warpAffine(ico, M, (w, h), flags=cv2.INTER_LINEAR) * clamp(pi * 2.5)
            blend_white(out, ia, ox, oy)
        # text slide-in from right with fade
        ptx = prog(t, t0 + 0.4, t0 + 1.05)
        if ptx > 0:
            et = ease_out_cubic(ptx)
            blend_white(out, cc['txt'] * et, ox + (1 - et) * 24, oy)

    # ---------------- headline
    # h1  نلتقي : right->left wipe + rise
    def head(n, t0, t1, mode):
        hd = heads[n]
        p = prog(t, t0, t1)
        if p <= 0: return
        e = ease_out_cubic(p)
        a = hd['a']; x, y = hd['x'], hd['y']
        if mode == 'wipe':
            a, _ = wipe_rtl(a, ease_in_out(p), feather=160)
            y += (1 - e) * 26
        elif mode == 'stretch':   # kashida "expands" from the right edge
            a, _ = wipe_rtl(a, ease_in_out(p), feather=200)
            sx = 0.80 + 0.20 * ease_out_expo(p)
            h, w = a.shape
            M = np.float32([[sx, 0, w - sx * w], [0, 1, 0]])
            a = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_LINEAR)
        elif mode == 'zoom':
            s = 1.0 + 0.22 * (1 - ease_out_expo(p))
            h, w = a.shape
            M = np.float32([[s, 0, w / 2 - s * w / 2], [0, s, h / 2 - s * h / 2]])
            a = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_LINEAR) * clamp(p * 1.8)
            if p < 0.6:
                a = cv2.GaussianBlur(a, (0, 0), max(0.1, 6 * (1 - p / 0.6)))
        # breathing glow
        glow_k = 0.22 + 0.10 * math.sin(2 * math.pi * 0.25 * t) + 0.45 * math.sin(math.pi * clamp(p))
        g, gp = pad_blur(a, 14) if mode != 'none' and p < 1 else (hd['glow'], hd['gp'])
        sh, sp = (pad_blur(a, 10) if p < 1 else (hd['shadow'], hd['sp']))
        darken(out, sh, x - sp, y - sp + 5, 0.22)
        screen_add(out, g, x - gp, y - gp, (255, 236, 200), glow_k * 0.55)
        blend_white(out, a, x, y)
        return a

    head('h1', 0.65, 1.75, 'wipe')
    head('h2a', 1.25, 2.45, 'stretch')
    head('h2b', 1.95, 2.85, 'zoom')

    # headline shine (light passing through the letters)
    for t0 in (3.2, 8.2):
        p = prog(t, t0, t0 + 1.2)
        if 0 < p < 1:
            pos = -300 + p * 1500
            for n, hd in heads.items():
                a = hd['a']; h, w = a.shape
                xs = np.arange(w, dtype=np.float32)[None, :] + hd['x']
                ys = np.arange(h, dtype=np.float32)[:, None] + hd['y']
                band = np.exp(-(((W - xs) + (ys - HY) * 0.45 - pos) / 70.0) ** 2)
                gl, gp = pad_blur(a * band, 10)
                screen_add(out, gl, hd['x'] - gp, hd['y'] - gp, (255, 230, 170), 0.9)

    # ---------------- particles (over everything, subtle)
    draw_particles(out, t, ease_out_cubic(prog(t, 0.3, 1.8)))

    # ---------------- vignette + final grade
    return np.clip(out, 0, 255)

VIGN = None
def finish(img):
    global VIGN
    if VIGN is None:
        d = np.sqrt(((XX - W / 2) / (W * 0.75)) ** 2 + ((YY - H / 2) / (H * 0.75)) ** 2)
        VIGN = (1 - 0.22 * np.clip(d, 0, 1) ** 2.2)[..., None]
    return np.clip(img * VIGN, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- main
bg = BG(args.bg)
if args.frames:
    want = sorted(int(f) for f in args.frames.split(','))
    i = 0
    for f in range(max(want) + 1):
        b = bg.frame()
        if f in want:
            img = finish(render(f / FPS, b))
            cv2.imwrite(f'{args.out}_{f:04d}.png', img[:, :, ::-1])
    sys.exit(0)

enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                        '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.2',
                        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                        '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)
for f in range(N):
    img = finish(render(f / FPS, bg.frame()))
    enc.stdin.write(img.tobytes())
    if f % 30 == 0: print('frame', f, flush=True)
enc.stdin.close(); enc.wait()
print('done', args.out)
