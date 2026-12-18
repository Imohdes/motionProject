"""The four Fund pavilion posters (Liqaat Al-Qassim 26), laid out in HTML and rendered
with Chromium.

  python scripts/poster_assets.py      # once: cut-outs and icons -> build/posters/assets
  python scripts/build_posters.py      # all four -> output/posters/
  python scripts/build_posters.py services journey

Fonts: SST Arabic Bold / Light / Roman in source/fonts/ (kept out of git, licensed).
Headlines mix Bold and Light; other text is Bold; list items are Roman.

Every poster is built from layer groups ([data-layer]); --layers also renders each group
on its own transparent PNG (used for the PSD).
"""
import json
import math
import os
import random
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "build", "posters", "assets")
HTML_DIR = os.path.join(ROOT, "build", "posters", "html")
OUT = os.path.join(ROOT, "output", "posters")
FONTS = os.path.join(ROOT, "source", "fonts")
BG = os.path.join(ROOT, "source", "background")
EL = os.path.join(ROOT, "source", "elements")

LAYERS = ["background", "light", "title-back", "scene", "graphics", "text", "fx"]

with open(os.path.join(ASSETS, "info.json")) as f:
    INFO = json.load(f)


def url(path):
    return "file://" + path


def icon(name):
    return url(os.path.join(ASSETS, "icons", name + ".png"))


CSS = """
@font-face { font-family: SSTB; src: url('{FONTS}/SST-Arabic-Bold.ttf'); }
@font-face { font-family: SSTL; src: url('{FONTS}/SST-Arabic-Light.ttf'); }
@font-face { font-family: SSTR; src: url('{FONTS}/SST-Arabic-Roman.ttf'); }
html, body { margin: 0; padding: 0; background: #0b3f6e; }
.poster { position: relative; overflow: hidden; direction: rtl; color: #fff; }
.layer { position: absolute; inset: 0; }
.abs { position: absolute; }
img.abs { display: block; }
.b { font-family: SSTB; }
.l { font-family: SSTL; }
.r { font-family: SSTR; }
.t { white-space: nowrap; line-height: 1; }
.shadow { text-shadow: 0 8px 40px rgba(0, 25, 60, .28); }
.grad { background: linear-gradient(180deg, #ffffff 30%, #d6fff0 100%);
        -webkit-background-clip: text; background-clip: text; color: transparent;
        padding: .35em .04em; }
.mint { color: #b9ffe4; }
.glass { border-radius: 34px;
         background: linear-gradient(140deg, rgba(255,255,255,.24), rgba(255,255,255,.07) 60%,
                                     rgba(255,255,255,.12));
         border: 1.5px solid rgba(255,255,255,.38);
         box-shadow: 0 24px 60px rgba(0, 25, 60, .28), inset 0 1px 0 rgba(255,255,255,.55);
         backdrop-filter: blur(18px) saturate(150%);
         -webkit-backdrop-filter: blur(18px) saturate(150%); }
.kicker { font-family: SSTB; letter-spacing: 0; display: flex; align-items: center; gap: 22px; }
.kicker::before { content: ''; width: 70px; height: 3px; border-radius: 3px;
                  background: linear-gradient(90deg, rgba(255,255,255,0), #9ff3d2); }
.bokeh { position: absolute; border-radius: 50%; mix-blend-mode: screen; }
.icon3d { filter: drop-shadow(0 18px 26px rgba(0, 25, 60, .35)); }
"""


# ---------------------------------------------------------------- shared pieces

def background(w, h):
    name = "liqaat_bg_%dx%d.jpg" % (w, h)
    return ('<img class="abs" src="%s" style="left:0;top:0;width:%dpx;height:%dpx">'
            % (url(os.path.join(BG, name)), w, h))


def glow(x, y, r, color, alpha):
    return ('<div class="abs" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;border-radius:50%%;'
            'background:radial-gradient(circle, rgba(%s,%.2f) 0%%, rgba(%s,0) 70%%);'
            'mix-blend-mode:screen"></div>' % (x - r, y - r, 2 * r, 2 * r, color, alpha, color))


def streak(cx, y, length, opacity=0.8, color="190,240,255"):
    """Anamorphic lens streak: a thin horizontal light line with a soft halo."""
    return ('<div class="abs" style="left:%dpx;top:%dpx;width:%dpx;height:4px;mix-blend-mode:screen;'
            'background:linear-gradient(90deg, rgba(%s,0), rgba(%s,%.2f) 50%%, rgba(%s,0));'
            'border-radius:4px"></div>'
            '<div class="abs" style="left:%dpx;top:%dpx;width:%dpx;height:40px;mix-blend-mode:screen;'
            'background:linear-gradient(90deg, rgba(%s,0), rgba(%s,%.2f) 50%%, rgba(%s,0));'
            'filter:blur(14px)"></div>'
            % (cx - length / 2, y - 2, length, color, color, opacity, color,
               cx - length * 0.35, y - 20, length * 0.7, color, color, opacity * 0.5, color))


def rays(w, opacity=0.55, top=0):
    return ('<img class="abs" src="%s" style="left:0;top:%dpx;width:%dpx;mix-blend-mode:screen;'
            'opacity:%.2f">' % (url(os.path.join(EL, "rays_photo.png")), top, w, opacity))


def sprite(name, cx, cy, width, opacity=1.0, rot=0):
    im = Image.open(os.path.join(EL, name + ".png"))
    hgt = width * im.height / im.width
    return ('<img class="abs" src="%s" style="left:%dpx;top:%dpx;width:%dpx;opacity:%.2f;'
            'transform:rotate(%ddeg)">' % (url(os.path.join(EL, name + ".png")), cx - width / 2,
                                          cy - hgt / 2, width, opacity, rot))


def scene(name, scale, anchor_y, cx, fade=None, anchor="top", extra_style=""):
    """Place a cut-out: its content top (anchor="top") or island underside
    (anchor="bottom") at anchor_y, island centre at cx. fade=(start, end) in canvas px."""
    inf = INFO[name]
    w, h = inf["w"] * scale, inf["h"] * scale
    left = cx - inf["cx"] * scale
    top = anchor_y - (inf["top"] if anchor == "top" else inf["bottom"]) * scale
    mask = ""
    if fade:
        a, b = ((fade[0] - top) / h * 100, (fade[1] - top) / h * 100)
        mask = ("-webkit-mask-image:linear-gradient(to bottom,#000 %.2f%%,rgba(0,0,0,0) %.2f%%);"
                "mask-image:linear-gradient(to bottom,#000 %.2f%%,rgba(0,0,0,0) %.2f%%);" % (a, b, a, b))
    return ('<img class="abs" src="%s" style="left:%.1fpx;top:%.1fpx;width:%.1fpx;%s%s">'
            % (url(os.path.join(ASSETS, name + "_cut.png")), left, top, w, mask, extra_style),
            dict(left=left, top=top, scale=scale))


def bokeh(w, h, seed, n, region):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = region
    out = []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        r = rnd.choice([3, 4, 5, 6, 8, 10, 14, 20])
        col = rnd.choice(["255,236,200", "190,255,230", "255,210,150", "200,235,255"])
        a = rnd.uniform(0.25, 0.75) if r < 10 else rnd.uniform(0.12, 0.3)
        out.append('<div class="bokeh" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;'
                   'background:radial-gradient(circle, rgba(%s,%.2f) 0%%, rgba(%s,0) 70%%)"></div>'
                   % (x - r, y - r, 2 * r, 2 * r, col, a, col))
    return "".join(out)


def fx(w, h):
    """Vignette and film grain."""
    return ('<div class="abs" style="left:0;top:0;width:%dpx;height:%dpx;mix-blend-mode:multiply;'
            'background:radial-gradient(120%% 85%% at 50%% 42%%, rgba(0,0,0,0) 58%%, '
            'rgba(2,28,60,.42) 100%%)"></div>'
            '<svg class="abs" width="%d" height="%d" style="left:0;top:0;mix-blend-mode:overlay;'
            'opacity:.16"><filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".85" '
            'numOctaves="2" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/>'
            '</filter><rect width="100%%" height="100%%" filter="url(#grain)"/></svg>'
            % (w, h, w, h))


def page(name, w, h, layers):
    body = "".join('<div class="layer" data-layer="%s">%s</div>' % (k, layers.get(k, ""))
                   for k in LAYERS)
    html = ('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>%s'
            '</style></head><body><div class="poster" style="width:%dpx;height:%dpx">%s</div>'
            '</body></html>' % (CSS.replace('{FONTS}', url(FONTS)), w, h, body))
    os.makedirs(HTML_DIR, exist_ok=True)
    path = os.path.join(HTML_DIR, name + ".html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


def split_grad(cls, content):
    """Gradient text goes on an inline span (its padding keeps hamzas and dots unclipped
    without moving the line)."""
    if "grad" in cls.split():
        return cls.replace("grad", ""), '<span class="grad">%s</span>' % content
    return cls, content


def text(x_right, y, size, content, cls="b", extra=""):
    """A text line anchored at its right edge (RTL) and its top."""
    cls, content = split_grad(cls, content)
    return ('<div class="abs t %s" style="right:%dpx;top:%dpx;font-size:%dpx;%s">%s</div>'
            % (cls, x_right, y, size, extra, content))


def ctext(w, y, size, content, cls="b", extra=""):
    """A centred text line."""
    cls, content = split_grad(cls, content)
    return ('<div class="abs t %s" style="left:0;width:%dpx;top:%dpx;font-size:%dpx;'
            'text-align:center;%s">%s</div>' % (cls, w, y, size, extra, content))


# ---------------------------------------------------------------- 1. services in your hands

def poster_services():
    w, h = 1341, 2000
    L = {}
    L["background"] = background(w, h)
    L["light"] = (rays(w, 0.6) + glow(670, 1150, 520, "255,214,150", 0.38)
                  + glow(670, 1050, 760, "159,243,210", 0.22))
    L["text"] = ctext(w, 150, 44, '<span class="kicker" style="justify-content:center">'
                      'صندوق تنمية الموارد البشرية</span>', "b", "opacity:.95")
    L["title-back"] = (ctext(w, 255, 178, "خدماتنا", "l grad shadow")
                       + ctext(w, 430, 262, "بين يديك!", "b shadow"))
    img, pos = scene("hands", 0.66, 660, 670)
    # Services orbiting the island: a ring behind the island, icons on it outside the island.
    cx, cy, rx, ry, rot = 670, 1080, 600, 300, -8
    ring = ('<svg class="abs" width="%d" height="%d" style="left:0;top:0;overflow:visible"><defs>'
            '<linearGradient id="og" x1="0" x2="1"><stop offset="0" stop-color="#ffb565"/>'
            '<stop offset=".5" stop-color="#9ff3d2"/><stop offset="1" stop-color="#5ad1ff"/>'
            '</linearGradient><filter id="ob"><feGaussianBlur stdDeviation="7"/></filter></defs>'
            '<g transform="rotate(%d %d %d)">'
            '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="url(#og)" stroke-width="12" '
            'opacity=".45" filter="url(#ob)"/>'
            '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="url(#og)" stroke-width="3" '
            'stroke-linecap="round" stroke-dasharray="2 14"/></g></svg>'
            % (w, h, rot, cx, cy, cx, cy, rx, ry, cx, cy, rx, ry))
    def on_ring(t, name, size):
        a, r = math.radians(t), math.radians(rot)
        x, y = rx * math.cos(a), ry * math.sin(a)
        x, y = cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)
        return ('%s<img class="abs icon3d" src="%s" style="left:%dpx;top:%dpx;width:%dpx">'
                % (glow(x, y, size * 0.75, "159,243,210", 0.35), icon(name), x - size / 2, y - size / 2, size))
    L["scene"] = ring + img
    L["graphics"] = (on_ring(-150, "laptop", 130) + on_ring(-32, "gradcap", 134)
                     + on_ring(180, "wallet", 150) + on_ring(2, "rocket", 150)
                     + on_ring(146, "compass", 128) + on_ring(36, "jobsearch", 132)
                     + sprite("id_05", 120, 790, 140) + sprite("ph_09", 1225, 740, 140)
                     + bokeh(w, h, 1, 60, (60, 600, 1280, 1500)))
    L["light"] += streak(670, 668, 1100, 0.7)
    L["fx"] = fx(w, h)
    return "services", w, h, L


# ---------------------------------------------------------------- 2. your journey companion

WHITE_ICONS = os.path.join(ROOT, "output", "icons")


def orb(cx, cy, name, label, progress, r=98):
    """A frosted glass orb with a white line icon, a progress ring (how far along the
    journey this step is) and its label underneath."""
    ring_r = r + 16
    circ = 2 * math.pi * ring_r
    return (
        glow(cx, cy, r * 1.9, "159,243,210", 0.45)
        + '<div class="abs" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;border-radius:50%%;'
          'background:radial-gradient(circle at 32%% 26%%, rgba(255,255,255,.5), rgba(255,255,255,.1) 55%%, '
          'rgba(159,243,210,.22) 100%%);border:2px solid rgba(255,255,255,.65);'
          '-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);'
          'box-shadow:0 0 70px rgba(159,243,210,.55), 0 30px 60px rgba(0,30,70,.3), '
          'inset 0 -14px 34px rgba(0,60,100,.28), inset 0 10px 24px rgba(255,255,255,.4)"></div>'
          % (cx - r, cy - r, 2 * r, 2 * r)
        + '<svg class="abs" width="%d" height="%d" style="left:%dpx;top:%dpx;overflow:visible">'
          '<defs><linearGradient id="rg%d" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/>'
          '<stop offset="1" stop-color="#9ff3d2"/></linearGradient></defs>'
          '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="rgba(255,255,255,.22)" stroke-width="3"/>'
          '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="url(#rg%d)" stroke-width="6" '
          'stroke-linecap="round" stroke-dasharray="%.1f %.1f" transform="rotate(-90 %d %d)" '
          'style="filter:drop-shadow(0 0 8px #9ff3d2)"/></svg>'
          % (2 * ring_r + 20, 2 * ring_r + 20, cx - ring_r - 10, cy - ring_r - 10, cx,
             ring_r + 10, ring_r + 10, ring_r,
             ring_r + 10, ring_r + 10, ring_r, cx, circ * progress, circ, ring_r + 10, ring_r + 10)
        + '<img class="abs" src="%s" style="left:%dpx;top:%dpx;width:%dpx;'
          'filter:drop-shadow(0 0 14px rgba(190,255,230,.85)) drop-shadow(0 6px 10px rgba(0,40,80,.35))">'
          % (url(os.path.join(WHITE_ICONS, name + ".png")), cx - r * 0.62, cy - r * 0.62, r * 1.24)
        + '<div class="abs t r shadow" style="left:%dpx;width:320px;top:%dpx;font-size:64px;'
          'text-align:center">%s</div>' % (cx - 160, cy + r + 30, label))


def light_trail(w, h, d, sparkles):
    """A light-painting trail: warm gold into mint, a wide glow, a bright core, sparkles."""
    out = ['<svg class="abs" width="%d" height="%d" style="left:0;top:0;overflow:visible"><defs>'
           '<linearGradient id="lt" gradientUnits="userSpaceOnUse" x1="640" y1="1250" x2="0" y2="1800">'
           '<stop offset="0" stop-color="#ffd58c"/><stop offset=".45" stop-color="#bfffe6"/>'
           '<stop offset="1" stop-color="#6fdcff"/></linearGradient>'
           '<filter id="lb" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="14"/></filter>'
           '<filter id="lm" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="4"/></filter>'
           '</defs>' % (w, h),
           '<path d="%s" fill="none" stroke="url(#lt)" stroke-width="34" opacity=".45" filter="url(#lb)" '
           'style="mix-blend-mode:screen"/>' % d,
           '<path d="%s" fill="none" stroke="url(#lt)" stroke-width="10" opacity=".8" filter="url(#lm)"/>' % d,
           '<path d="%s" fill="none" stroke="#fffdf4" stroke-width="3.5" stroke-linecap="round"/>' % d]
    for (x, y, r) in sparkles:
        out.append('<path d="M{x},{t} Q{x},{y} {rr},{y} Q{x},{y} {x},{b} Q{x},{y} {l},{y} Q{x},{y} {x},{t} Z" '
                   'fill="#fff" style="filter:drop-shadow(0 0 8px #bfffe6)"/>'
                   .format(x=x, y=y, t=y - r, b=y + r, l=x - r, rr=x + r))
    out.append('</svg>')
    return "".join(out)


def poster_journey():
    w, h = 1200, 2000
    L = {}
    L["background"] = background(w, h)
    L["light"] = (rays(w, 0.7) + glow(640, 860, 480, "255,215,150", 0.5)
                  + glow(600, 1000, 760, "159,243,210", 0.2) + streak(600, 548, 1100, 0.75))
    # The title sits behind the island: the Kingdom Centre rises through "مسيرتك" and the
    # word shows through its arch.
    L["title-back"] = (ctext(w, 110, 140, "رفيق", "l grad shadow")
                       + ctext(w, 235, 300, "مسيرتك", "b shadow"))
    sc = 0.88
    img, pos = scene("journey", sc, 462, 600, fade=(1300, 1480))
    L["scene"] = img
    # The companion: the floating compass light on the island leads a light trail out of
    # the scene, down through the three steps of the journey (right to left).
    comp = (pos["left"] + 908 * sc, pos["top"] + 1175 * sc)
    o = [(955, 1712), (600, 1712), (245, 1712)]
    d = ("M %d %d C %d %d, %d %d, %d %d C %d %d, %d %d, %d %d C %d %d, %d %d, %d %d C %d %d, %d %d, %d %d"
         % (comp[0], comp[1], comp[0] + 120, comp[1] + 60, 1060, 1420, o[0][0], o[0][1],
            o[0][0] - 70, o[0][1] + 140, o[1][0] + 110, o[1][1] + 110, o[1][0], o[1][1],
            o[1][0] - 110, o[1][1] - 110, o[2][0] + 110, o[2][1] - 110, o[2][0], o[2][1],
            o[2][0] - 80, o[2][1] + 120, 40, 1860, -60, 1820))
    sparkles = [(comp[0] + 150, comp[1] + 90, 9), (1045, 1520, 12), (780, 1790, 8), (420, 1632, 10),
                (130, 1820, 9), (1110, 1640, 6)]
    L["graphics"] = (
        glow(comp[0], comp[1], 140, "255,230,170", 0.7)
        + light_trail(w, h, d, sparkles)
        + '<div class="abs glass" style="left:%dpx;top:1462px;width:760px;height:100px;border-radius:60px">'
          '</div>' % ((w - 760) / 2)
        + orb(o[0][0], o[0][1], "guidance", "يُرشد", 1 / 3, 92)
        + orb(o[1][0], o[1][1], "training", "ويُدرب", 2 / 3, 92)
        + orb(o[2][0], o[2][1], "empowerment", "ويمكّن", 1.0, 92)
        + sprite("id_05", 95, 700, 130) + sprite("ph_09", 1115, 690, 130)
        + bokeh(w, h, 2, 60, (40, 600, 1160, 1580)))
    L["text"] = ctext(w, 1488, 50, "في رحلتك التعليمية والمهنية", "b")
    L["fx"] = fx(w, h)
    return "journey", w, h, L


# ---------------------------------------------------------------- 3. programmes

PROGRAMMES = [  # (icon, name), right column first, top to bottom
    ("compass", "التوجيه والإرشاد المهني"),
    ("hardhat", "التدريب على رأس العمل"),
    ("laptop", "التدريب الإلكتروني"),
    ("gradcap", "دعم التدريب"),
    ("puzzle", "المواءمة الوظيفية"),
    ("wallet", "دعم الدخل"),
    ("rocket", "التمكين"),
    ("jobsearch", "إعانة البحث عن عمل"),
]


def poster_programmes():
    w, h = 1200, 2000
    L = {}
    L["background"] = background(w, h)
    L["light"] = (rays(w, 0.5) + glow(600, 1500, 520, "255,214,150", 0.35)
                  + glow(600, 820, 640, "159,243,210", 0.16))
    L["text"] = ctext(w, 130, 42, '<span class="kicker" style="justify-content:center">'
                      'صندوق تنمية الموارد البشرية</span>', "b")
    L["title-back"] = ctext(w, 215, 182, '<span class="b">برامج </span><span class="l grad">وممكنات</span>',
                            "b shadow")
    img, pos = scene("training", 0.8, 1790, 600, fade=(1560, 1840), anchor="bottom")
    L["scene"] = img
    cards = []
    cw, ch, gap_x, gap_y, top = 500, 132, 40, 26, 500
    for i, (ic, name) in enumerate(PROGRAMMES):
        col, row = i % 2, i // 2
        x = w - 80 - cw - col * (cw + gap_x)  # right column first (RTL)
        y = top + row * (ch + gap_y)
        cards.append(
            '<div class="abs glass" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx"></div>'
            '<img class="abs icon3d" src="%s" style="left:%dpx;top:%dpx;width:118px">'
            '<div class="abs t b" style="right:%dpx;top:%dpx;font-size:28px;opacity:.78">برنامج</div>'
            '<div class="abs t r" style="right:%dpx;top:%dpx;font-size:41px">%s</div>'
            % (x, y, cw, ch, icon(ic), x + cw - 96, y + ch / 2 - 66,
               w - (x + cw) + 118, y + 20, w - (x + cw) + 118, y + 60, name))
    L["graphics"] = ("".join(cards) + sprite("id_05", 110, 1180, 130) + sprite("ph_09", 1110, 1200, 130)
                     + bokeh(w, h, 3, 45, (40, 1150, 1160, 1700)))
    L["light"] += streak(600, 420, 1000, 0.6)
    L["fx"] = fx(w, h)
    return "programmes", w, h, L


# ---------------------------------------------------------------- 4. start your journey

def poster_steps():
    w, h = 1341, 2000
    L = {}
    L["background"] = background(w, h)
    L["light"] = (rays(w, 0.6) + glow(670, 820, 460, "255,220,160", 0.4)
                  + glow(670, 960, 720, "159,243,210", 0.18))
    L["title-back"] = (ctext(w, 120, 150, '<span class="l grad">ابدأ </span><span class="b">رحلتك</span>',
                             "shadow")
                       + ctext(w, 290, 300, "المهنية", "b shadow"))
    img, pos = scene("skyline_woman", 1.1, 600, 670, fade=(1330, 1640))
    L["scene"] = img
    # Floating stepping stones climbing to the compass: "your steps", one platform at a time.
    stones = [(440, 1880, 138), (215, 1762, 112), (425, 1646, 90), (235, 1540, 74)]
    svg = ['<svg class="abs" width="%d" height="%d" style="left:0;top:0;overflow:visible"><defs>'
           '<linearGradient id="st" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2fffa" '
           'stop-opacity=".95"/><stop offset="1" stop-color="#8eeccf" stop-opacity=".8"/></linearGradient>'
           '<linearGradient id="ss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a8fa8"/>'
           '<stop offset="1" stop-color="#0d4466"/></linearGradient>'
           '<linearGradient id="sb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9ff3d2" '
           'stop-opacity=".45"/><stop offset="1" stop-color="#9ff3d2" stop-opacity="0"/></linearGradient>'
           '<filter id="sg" x="-50%%" y="-50%%" width="200%%" height="200%%"><feGaussianBlur stdDeviation="10"/>'
           '</filter></defs>' % (w, h)]
    # dotted glowing route through the stones, bottom to top
    d = "M%d,%d" % (stones[0][0], stones[0][1] - 8)
    for (x0, y0, _), (x1, y1, _) in zip(stones, stones[1:]):
        d += " C%d,%d %d,%d %d,%d" % (x0, y0 - 70, x1, y1 + 60, x1, y1 - 8)
    svg.append('<path d="%s" fill="none" stroke="#9ff3d2" stroke-width="10" opacity=".35" filter="url(#sg)"/>'
               '<path d="%s" fill="none" stroke="#dffff3" stroke-width="4" stroke-linecap="round" '
               'stroke-dasharray="1 13"/>' % (d, d))
    for (x, y, rx) in reversed(stones):
        ry, t = rx * 0.3, rx * 0.2
        svg.append('<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="#9ff3d2" opacity=".55" filter="url(#sg)"/>'
                   '<path d="M%d,%d L%d,%d A%d,%d 0 0 0 %d,%d L%d,%d A%d,%d 0 0 1 %d,%d Z" '
                   'fill="url(#ss)" opacity=".95"/>'
                   '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#sb)" filter="url(#sg)"/>'
                   '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#st)" stroke="#ffffff" '
                   'stroke-opacity=".9" stroke-width="2.5"/>'
                   '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="none" stroke="#5fd6b4" stroke-width="2" '
                   'opacity=".7"/>'
                   % (x, y + t, rx * 1.05, ry * 1.4,
                      x - rx, y, x - rx, y + t, rx, ry, x + rx, y + t, x + rx, y, rx, ry, x - rx, y,
                      x, y + t + rx * 0.35, rx * 0.7, rx * 0.35,
                      x, y, rx, ry, x, y, rx * 0.62, ry * 0.62))
    svg.append('</svg>')
    steps = ["".join(svg)]
    tx, ty, _ = stones[-1]
    steps.append(glow(tx, ty - 80, 160, "159,243,210", 0.5))
    steps.append('<img class="abs icon3d" src="%s" style="left:%dpx;top:%dpx;width:180px">'
                 % (icon("compass"), tx - 90, ty - 176))
    L["graphics"] = ("".join(steps) + sprite("id_05", 120, 930, 150) + sprite("ph_09", 1220, 860, 150)
                     + bokeh(w, h, 4, 55, (40, 620, 1300, 1500)))
    L["text"] = (text(80, 1660, 74, "بإرشاد مهني يساعدك", "l shadow")
                 + text(80, 1764, 74, 'على <span class="b mint">تحديد خطواتك!</span>', "l shadow"))
    L["light"] += streak(670, 640, 1100, 0.65)
    L["fx"] = fx(w, h)
    return "steps", w, h, L


POSTERS = {"services": poster_services, "journey": poster_journey,
           "programmes": poster_programmes, "steps": poster_steps}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    with_layers = "--layers" in sys.argv
    jobs, made = [], []
    os.makedirs(OUT, exist_ok=True)
    for key, fn in POSTERS.items():
        if args and key not in args:
            continue
        name, w, h, L = fn()
        html = page(name, w, h, L)
        png = os.path.join(OUT, "%s_%dx%d.png" % (name, w, h))
        jobs.append(dict(html=html, out=png, w=w, h=h))
        if with_layers:
            lay = os.path.join(OUT, "layers", name)
            os.makedirs(lay, exist_ok=True)
            for i, k in enumerate(LAYERS, 1):
                jobs.append(dict(html=html, out=os.path.join(lay, "%d_%s.png" % (i, k)), w=w, h=h, only=k))
        made.append(png)
    job_file = os.path.join(HTML_DIR, "jobs.json")
    with open(job_file, "w") as f:
        json.dump(jobs, f)
    subprocess.run(["node", os.path.join(ROOT, "scripts", "render_html.js"), job_file], check=True)
    for png in made:
        Image.open(png).convert("RGB").save(png[:-4] + ".jpg", quality=95, subsampling=0)


if __name__ == "__main__":
    main()
