"""HR phone scene on the Liqaat background (1341x2000), in place of the metro scene.

A floating 3D phone in chrome and warm gold showing the Hadaf page of the Fund's website,
cards and round buttons around it: a rising chart, a checklist and a five-star candidate
card, and HR icons on the buttons (handshake, team, ID badge, organisation chart, star,
briefcase, target, calendar, checklist).

Sources (source/scenes):
  hr_phone.jpg          the phone on white (1520x2688)
  hr_phone_alpha.png    its background-removal alpha
  hr_phone_screen.png   the website screenshot shown on the phone (920x2000)

The screenshot is put on the screen with the screen's own perspective, behind the cards in
front of it, with a little gloss, a soft edge at the bezel and the cards' shadows. The
chart cards are moved a little to the right so the Hadaf logo stays clear, and the two
magnifier buttons (one in front of the screen, one beside it) are taken out.

The phone is centred in the lower part of the canvas, the top stays free for text. Behind
it a soft warm glow, under it a faded reflection and a little mist in the background's own
colours, and the same identity elements as the other 1341x2000 scene.

    python scripts/build_hr_phone.py
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build import (BACKGROUNDS, blur, hexrgb, load, over, screen, smoothstep,  # noqa: E402
                   sprite_layer, to8)
import build_scenes as S  # noqa: E402

SRC = os.path.join(ROOT, "source", "scenes")
OUT = os.path.join(ROOT, "output", "scenes", "1341x2000")
NAME = "hr_phone"
W, H = 1341, 2000
TOP, BOTTOM = 780, 1840          # the phone (with its buttons) spans these canvas rows
REFLECTION = (0.22, 230)         # opacity at the phone's foot, and how far down it fades (px)
# The phone screen, in the source image: corners TL, TR, BR, BL (inside the gold bezel) and
# the corner radius in screenshot pixels.
SCREEN = [(548, 629), (955, 713), (980, 1930), (539, 1953)]
SCREEN_RADIUS = 60
# In front of the screen: the checklist card and the five-star card stack (they stay), and
# the chart card stack, moved STACK_DX px to the right.
CHECKLIST = [(462, 1440), (728, 1440), (728, 1823), (462, 1823)]
STARS = [(690, 1400), (696, 1386), (710, 1380), (790, 1388), (1000, 1404), (1000, 1900),
         (712, 1895), (696, 1888), (690, 1875)]
STACK = [(813, 812), (818, 800), (836, 790), (876, 772), (900, 758), (935, 741), (1060, 768),
         (1165, 785), (1190, 805), (1190, 1105), (1100, 1138), (900, 1124), (860, 1122),
         (830, 1114), (813, 1100)]
STACK_DX = 55
# Buttons taken out (centre x, centre y, radius with the glow): the magnifier in front of
# the screen and the one beside the phone. PHONE_EDGE: right edge of the phone's frame.
DROP = [(910, 1257, 72), (1048, 1218, 75)]
PHONE_EDGE = 992
ELEMENTS = [  # (sprite, centre x, centre y, scale, opacity), as in the metro scene
    ("id_05", 1235, 1000, 0.44, 1.0),
    ("ph_09", 110, 930, 0.5, 1.0),
    ("id_04", 100, 1880, 0.38, 1.0),
]


def poly_mask(pts, shape):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts) * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    return m.astype(np.float32) / 255


def dress(fg, a):
    """The website on the screen, the chart cards moved, two buttons out (source pixels)."""
    h, w = a.shape
    fg, a = fg.copy(), a.copy()
    yy, xx = np.mgrid[0:h, 0:w]

    # The screen's area, from a rounded rectangle in screenshot space.
    shot = Image.open(os.path.join(SRC, NAME + "_screen.png")).convert("RGB")
    sw, sh = 600, round(600 * shot.height / shot.width)      # near the size it lands at
    shot = np.asarray(shot.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    rr = np.zeros((sh, sw), np.uint8)
    r = round(SCREEN_RADIUS * sw / 920)
    cv2.rectangle(rr, (r, 0), (sw - 1 - r, sh - 1), 255, -1)
    cv2.rectangle(rr, (0, r), (sw - 1, sh - 1 - r), 255, -1)
    for cx, cy in ((r, r), (sw - 1 - r, r), (sw - 1 - r, sh - 1 - r), (r, sh - 1 - r)):
        cv2.circle(rr, (cx, cy), r, 255, -1, cv2.LINE_AA)
    hm = cv2.getPerspectiveTransform(np.float32([(0, 0), (sw, 0), (sw, sh), (0, sh)]),
                                     np.float32(SCREEN))
    disp = cv2.warpPerspective(shot, hm, (w, h), flags=cv2.INTER_CUBIC)
    scr = cv2.warpPerspective(rr.astype(np.float32) / 255, hm, (w, h), flags=cv2.INTER_LINEAR)

    # 1. Buttons out: beside the phone they go; on the frame, each column is bridged from
    #    above the button to below it.
    drop = np.zeros((h, w), bool)
    for cx, cy, rad in DROP:
        drop |= (xx - cx) ** 2 + (yy - cy) ** 2 <= rad ** 2
    a[drop & (xx > PHONE_EDGE)] = 0
    for x in range(w):
        col = np.flatnonzero(drop[:, x])
        if x > PHONE_EDGE or not len(col):
            continue
        r0, r1 = col[0] - 2, col[-1] + 2
        t = ((np.arange(r0, r1 + 1) - r0) / (r1 - r0))[:, None]
        fg[r0:r1 + 1, x] = fg[r0, x] * (1 - t) + fg[r1, x] * t
        a[r0:r1 + 1, x] = a[r0, x] * (1 - t[:, 0]) + a[r1, x] * t[:, 0]

    # 2. The chart cards, cut out and moved to the right.
    old = poly_mask(STACK, (h, w)) * a
    move = np.float32([[1, 0, STACK_DX], [0, 1, 0]])
    st_rgb = cv2.warpAffine(fg, move, (w, h), flags=cv2.INTER_LINEAR)
    st_a = cv2.warpAffine(old, move, (w, h), flags=cv2.INTER_LINEAR)
    # Off the screen, what they leave uncovered is the phone's frame: taken from the frame
    # further down (it runs straight, leaning a little).
    gap = (old > 0.05) & (st_a < 0.95) & (scr < 0.5) & (yy < 900)
    gy, gx = np.nonzero(gap)
    fg[gy, gx] = fg[np.minimum(gy + 400, h - 1), np.minimum(gx + 8, w - 1)]
    a[gy, gx] = a[np.minimum(gy + 400, h - 1), np.minimum(gx + 8, w - 1)]

    # 3. The website on the screen, behind the cards that stay in front of it.
    front = np.maximum(poly_mask(CHECKLIST, (h, w)), poly_mask(STARS, (h, w)))
    front = blur(front, 1.0)
    dist = cv2.distanceTransform((scr > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    disp = disp * (1 - 0.22 * np.exp(-dist / 5))[..., None]          # soft edge at the bezel
    gloss = np.clip(1 - ((xx - 540) + (yy - 620) * 0.45) / 520, 0, 1) ** 2
    disp = disp + (1 - disp) * (0.10 * gloss)[..., None]              # glass sheen
    shadow = blur(cv2.warpAffine(np.maximum(front, st_a), np.float32([[1, 0, -10], [0, 1, 10]]),
                                 (w, h)), 12)
    disp = disp * (1 - 0.35 * shadow)[..., None]                      # the cards' shadows
    vis = scr * (1 - front)
    fg = fg * (1 - vis[..., None]) + disp * vis[..., None]
    a = np.maximum(a, vis)

    # 4. The chart cards back on top.
    fg, a = over(fg, a, st_rgb, st_a)
    return np.clip(fg, 0, 1).astype(np.float32), np.clip(a, 0, 1).astype(np.float32)


def main():
    img = load(os.path.join(SRC, NAME + ".jpg"), "RGB")
    a_src = load(os.path.join(SRC, NAME + "_alpha.png"), "L")
    fg_src = S.decontaminate(img, a_src)      # no white fringe from the old background
    fg_src, a_src = dress(fg_src, a_src)

    ys_src, xs_src = np.nonzero(a_src > 0.5)
    y0, y1 = ys_src.min(), ys_src.max()
    x0, x1 = xs_src.min(), xs_src.max()
    sc = (BOTTOM - TOP) / (y1 - y0)
    dx = W / 2 - (x0 + x1) / 2 * sc
    dy = TOP - y0 * sc
    fg = np.clip(S.place(fg_src, sc, dx, dy, W, H), 0, 1)
    a = np.clip(S.place(a_src, sc, dx, dy, W, H), 0, 1)

    # Reflection: the phone flipped below its foot, faint and fading out.
    foot = int(round(dy + y1 * sc))
    ys = np.arange(H, dtype=np.float32)[:, None]
    flip_rows = np.clip(2 * foot - np.arange(H), 0, H - 1)
    r_rgb, r_a = fg[flip_rows], a[flip_rows]
    below = (np.arange(H) > foot)[:, None]
    fade = (1 - smoothstep(foot, foot + REFLECTION[1], ys)) * REFLECTION[0]
    r_a = blur(r_a * below * fade, 3)
    r_rgb = blur(r_rgb, 3)

    bg = load(os.path.join(BACKGROUNDS, "liqaat_bg_1341x2000.jpg"), "RGB")
    # Soft light behind the phone so it sits in the scene (as in the island scenes).
    base = screen(bg, hexrgb("#ffdc96") * blur(a, 70)[..., None], 0.26)
    base = screen(base, hexrgb("#9ff3d2") * blur(a, 170)[..., None], 0.14)
    # A pool of warm light on the floor under it.
    xs = np.arange(W, dtype=np.float32)[None, :]
    pool = np.exp(-(((xs - W / 2) / 330) ** 2) - (((ys - foot - 20) / 45) ** 2))
    base = screen(base, hexrgb("#ffdc96") * pool[..., None], 0.35)

    # Mist under the phone in the background's own colours.
    under = blur(a, 50) * smoothstep(foot - 260, foot - 20, ys)
    mist_a = np.clip(blur(under, 90) * 0.5, 0, 0.35)
    mist_a = (mist_a * (1 - smoothstep(foot, foot + 220, ys))).astype(np.float32)
    mist_rgb = (blur(bg, 60) * 0.65 + 0.35).astype(np.float32)

    el_rgb, el_a = sprite_layer(W, H, ELEMENTS)
    comp, comp_a = over(base, np.ones((H, W), np.float32), el_rgb, el_a)
    comp, comp_a = over(comp, comp_a, r_rgb, r_a)
    comp, comp_a = over(comp, comp_a, fg, a)
    comp, comp_a = over(comp, comp_a, mist_rgb, mist_a)
    rng = np.random.default_rng(41)
    comp = np.clip(comp + rng.normal(0, 0.006, (H, W, 1)).astype(np.float32), 0, 1)

    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, NAME + "_liqaat_1341x2000")
    final = Image.fromarray(to8(comp))
    final.save(stem + ".png", optimize=True)
    final.save(stem + ".jpg", quality=95, subsampling=0)

    layers = [
        ("Background", Image.fromarray(to8(base)).convert("RGBA")),
        ("Elements", Image.fromarray(np.dstack([to8(el_rgb), to8(el_a)]), "RGBA")),
        ("Reflection", Image.fromarray(np.dstack([to8(r_rgb), to8(r_a)]), "RGBA")),
        ("Phone", Image.fromarray(np.dstack([to8(fg), to8(a)]), "RGBA")),
        ("Mist", Image.fromarray(np.dstack([to8(mist_rgb), to8(mist_a)]), "RGBA")),
    ]
    lay = os.path.join(OUT, "layers", NAME)
    os.makedirs(lay, exist_ok=True)
    for f in os.listdir(lay):
        os.remove(os.path.join(lay, f))
    for i, (label, im) in enumerate(layers, 1):
        im.save(os.path.join(lay, "%d_%s.png" % (i, label.lower())), optimize=True)
    try:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
        psd = PSDImage.new("RGB", (W, H))
        for label, im in layers:
            psd.append(PixelLayer.frompil(im, psd, label))
        psd.save(stem + "_layers.psd")
    except Exception as e:  # PSD is a bonus; PNG layers are always written
        print("PSD export skipped:", e)
    print("built", NAME, "top", TOP, "foot", foot, "scale %.3f" % sc)


if __name__ == "__main__":
    main()
