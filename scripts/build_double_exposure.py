"""Double-exposure portrait on the Liqaat background (1200x2000), no text.

The man from the construction scene, chest up, without the hard hat. Inside him, in our
warm miniature style and with no people, three layers from bottom to top: a modern training
hall (training), a construction site with a welder in a hard hat seen only as a silhouette
(guidance), a modern office workspace (empowerment). The gold is balanced towards the
background's teal and blue, and a subtle rim light runs along him: orange from the left,
green from the right. The Riyadh skyline (Kingdom Centre,
Al Faisaliyah, a crane) stands behind him; neon identity elements around him.

Sources (source/scenes):
  career_journey.jpg          the generated image (1600x2000)
  career_journey_sky.png      SAM mask of its sky
  career_journey_person.png   background-removal alpha of the man (limited to his outline)

His lower part dissolves into the old gradient: that gradient is fitted as a smooth
surface, keyed, and unmixed from the colours before they go on our background.

    python scripts/build_double_exposure.py
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build import (BACKGROUNDS, blur, hexrgb, load, over, rays_layer, screen,  # noqa: E402
                   smoothstep, sprite_layer, to8)
import build_scenes as S  # noqa: E402

SRC = os.path.join(ROOT, "source", "scenes")
OUT = os.path.join(ROOT, "output", "scenes", "1200x2000")
NAME = "career_journey"
W, H = 1200, 2000
SCALE = 0.6           # size on the canvas (chest up, as the first version)
HEAD_TOP = 700        # where the top of his head lands (as the first version)
CENTRE_X = 790        # body centre in the source image
FADE_SRC = (1740, 1960)  # bottom fade, in source rows (under the cap, to the image end)
CITY_FADE = (980, 1120)  # the old gradient under the skyline fades out (source rows)
SIDE_FADE = 200       # the skyline fades out towards the image's own left and right edges
KEY_FROM = (1450, 1750)  # below this the man is keyed against the fitted gradient
# The Kingdom Centre arch: sky through the building.
HOLES = [[(1193, 568), (1246, 571), (1244, 594), (1237, 620), (1229, 644), (1224, 645),
          (1213, 620), (1200, 590)]]
ELEMENTS = [  # (sprite, centre x, centre y, scale, opacity), behind him
    ("ph_09", 215, 930, 0.62, 1.0),
    ("id_00", 985, 800, 0.55, 1.0),
    ("id_13", 1075, 1530, 0.6, 1.0),
    ("id_12", 140, 1290, 0.5, 0.9),
    ("id_17", 105, 1560, 0.42, 0.9),
    ("ph_04", 250, 1520, 0.8, 0.8),
    ("id_04", 1115, 1880, 0.36, 1.0),
]


def filled(alpha):
    """The background removal leaves the double exposure inside him half transparent: fill
    his outline, keep the cut-out's own soft edge (hair, sleeves)."""
    solid = (alpha > 0.5).astype(np.uint8)
    contours, _ = cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    inside = np.zeros_like(solid)
    cv2.drawContours(inside, [max(contours, key=cv2.contourArea)], -1, 1, -1)
    inside = cv2.erode(inside, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    return np.maximum(alpha, blur(inside.astype(np.float32), 2))


def fit_background(img, known, y0, degree=3, step=6):
    """Least-squares polynomial surface through the known background pixels below row y0."""
    h, w = known.shape
    ys, xs = np.mgrid[y0:h:step, 0:w:step]
    k = known[y0::step, ::step]
    terms = lambda x, y: np.stack([x ** i * y ** j for i in range(degree + 1)  # noqa: E731
                                   for j in range(degree + 1 - i)], -1)
    coef, *_ = np.linalg.lstsq(terms(xs[k] / w, ys[k] / h), img[y0::step, ::step][k], rcond=None)
    gy, gx = np.mgrid[0:h, 0:w]
    return (terms(gx / w, gy / h).reshape(-1, coef.shape[0]) @ coef).reshape(h, w, 3).astype(np.float32)


def cutout():
    img = load(os.path.join(SRC, NAME + ".jpg"), "RGB")
    sky = load(os.path.join(SRC, NAME + "_sky.png"), "L")
    cut = load(os.path.join(SRC, NAME + "_person.png"), "L")
    person = filled(cut)
    h, w = sky.shape
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    yy, xx = np.mgrid[0:h, 0:w]

    # Where he dissolves at the bottom: key against the fitted gradient.
    known = ((cut < 0.02) & (yy > 1050)) | (yy > 1965) | ((yy > 1650) & ((xx < 110) | (xx > w - 110)))
    bg = fit_background(img, known, 1050)
    key = smoothstep(0.02, 0.24, blur(np.abs(img - bg).max(-1), 6))
    lower = smoothstep(*KEY_FROM, ys)
    person = person * (1 - lower) + np.minimum(person, key) * lower

    city = S.sky_matte(img, S.clean_sky(sky), HOLES)
    city = city * (1 - smoothstep(*CITY_FADE, ys))
    city = city * smoothstep(0, SIDE_FADE, xs) * smoothstep(0, SIDE_FADE, w - xs)
    a = np.clip(np.maximum(city, person), 0, 1).astype(np.float32)

    fg = S.decontaminate(img, a)
    unmixed = np.clip(bg + (img - bg) / np.maximum(a, 0.08)[..., None], 0, 1)
    low = smoothstep(KEY_FROM[0] - 200, KEY_FROM[0], ys)[..., None]
    fg = fg * (1 - low) + unmixed * low
    return fg.astype(np.float32), a, person.astype(np.float32)


def grade(rgb, amount):
    """Balance the gold like the other scenes (cool glass and mist, warm lights): warm hues
    lose a little saturation, mids and the cream fog cool towards teal and blue, contrast
    comes up; only the brightest lights keep their warmth. `amount` is 0..1 per pixel."""
    hsv = cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2HSV)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    warm = np.exp(-((hue - 38) / 24) ** 2)
    hsv[..., 1] = sat * (1 - 0.3 * warm)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    cool = out * np.array([0.86, 0.99, 1.1], np.float32) + np.array([0, 0.01, 0.04], np.float32)
    cool = 0.5 + (cool - 0.5) * 1.12
    keep = smoothstep(0.93, 1.0, val)[..., None] * smoothstep(0.25, 0.5, sat)[..., None]
    cooled = cool * (1 - keep) + out * keep
    return np.clip(rgb * (1 - amount[..., None]) + cooled * amount[..., None], 0, 1)


def rim_light(person, cx, top_band):
    """Thin rim on his outline, orange from the left and green from the right, strongest
    on the head and shoulders; returns (inside rim, outside spill) per colour side."""
    edge = np.hypot(cv2.Sobel(blur(person, 3), cv2.CV_32F, 1, 0), cv2.Sobel(blur(person, 3), cv2.CV_32F, 0, 1))
    rim = person * np.clip(edge / 0.08, 0, 1)
    rim = np.clip(blur(rim, 2.5) * 1.6, 0, 1) * top_band
    xs = np.arange(W, dtype=np.float32)[None, :]
    right = smoothstep(cx - 90, cx + 90, xs)
    spill = np.clip(blur(rim, 18) * 2.2, 0, 1) * (1 - person)
    return rim * (1 - right), rim * right, spill * (1 - right), spill * right


def place(arr, sc, dx, dy):
    m = np.float32([[sc, 0, dx], [0, sc, dy]])
    return cv2.warpAffine(arr, m, (W, H), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def main():
    fg_src, a_src, p_src = cutout()
    head = load(os.path.join(SRC, NAME + "_person.png"), "L")
    rows = np.flatnonzero((head > 0.5).sum(1) > 20)
    dx = W / 2 - CENTRE_X * SCALE
    dy = HEAD_TOP - rows[0] * SCALE
    FADE = (dy + FADE_SRC[0] * SCALE, dy + FADE_SRC[1] * SCALE)
    fg = np.clip(place(fg_src, SCALE, dx, dy), 0, 1)
    a_full = np.clip(place(a_src, SCALE, dx, dy), 0, 1)
    p_full = np.clip(place(p_src, SCALE, dx, dy), 0, 1)
    ys = np.arange(H, dtype=np.float32)[:, None]
    a = a_full * (1 - smoothstep(FADE[0], FADE[1], ys))

    # Colour balance: the journey inside him and the skyline cool down, his face less so.
    collar = dy + 760 * SCALE
    head = 1 - smoothstep(collar - 40, collar + 60, ys)
    city = np.clip(a_full - p_full, 0, 1)
    amount = np.clip(p_full * (1 - head) * 0.9 + p_full * head * 0.3 + city * 0.55, 0, 1)
    fg = grade(fg, amount)

    # Rim light: orange from the left, green from the right.
    band = 1 - smoothstep(dy + 1150 * SCALE, dy + 1650 * SCALE, ys)
    rl, rr, sl, sr = rim_light(p_full, W / 2, band)
    orange, green = hexrgb("#ff9548"), hexrgb("#57ffb4")
    fg = screen(fg, orange * rl[..., None], 1.0)
    fg = screen(fg, green * rr[..., None], 0.95)

    bg = load(os.path.join(BACKGROUNDS, "liqaat_bg_1200x2000.jpg"), "RGB")
    # Light: identity rays from the top, a warm glow behind him, a mint halo around his head.
    r_rgb, r_a = rays_layer(W, H)
    base, _ = over(bg, np.ones((H, W), np.float32), r_rgb, r_a * 0.55)
    base = screen(base, hexrgb("#ffdc96") * blur(a, 70)[..., None], 0.16)
    base = screen(base, hexrgb("#9ff3d2") * blur(a, 180)[..., None], 0.22)
    # The rim lights spill a little onto the background around him.
    base = screen(base, orange * sl[..., None], 0.6)
    base = screen(base, green * sr[..., None], 0.55)
    halo = np.zeros((H, W), np.float32)
    cv2.circle(halo, (W // 2, HEAD_TOP + 130), 190, 1.0, -1)
    base = screen(base, hexrgb("#bfffe6") * blur(halo, 90)[..., None], 0.3)

    # Mist where the journey dissolves, in the background's own colours.
    under = a_full * smoothstep(FADE[0] - 150, FADE[1], ys)
    mist_a = np.clip(blur(under, 45) * 0.18 + blur(under, 120) * 0.2, 0, 0.25)
    mist_a = (mist_a * (1 - smoothstep(FADE[1] - 80, H + 100, ys))).astype(np.float32)
    mist_rgb = (blur(bg, 60) * 0.65 + 0.35).astype(np.float32)

    el_rgb, el_a = sprite_layer(W, H, ELEMENTS)
    comp, comp_a = over(base, np.ones((H, W), np.float32), el_rgb, el_a)
    comp, comp_a = over(comp, comp_a, fg, a)
    comp, comp_a = over(comp, comp_a, mist_rgb, mist_a)
    rng = np.random.default_rng(26)
    comp = np.clip(comp + rng.normal(0, 0.007, (H, W, 1)).astype(np.float32), 0, 1)

    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, NAME + "_liqaat_1200x2000")
    final = Image.fromarray(to8(comp))
    final.save(stem + ".png", optimize=True)
    final.save(stem + ".jpg", quality=95, subsampling=0)

    layers = [
        ("Background", Image.fromarray(to8(base)).convert("RGBA")),
        ("Elements", Image.fromarray(np.dstack([to8(el_rgb), to8(el_a)]), "RGBA")),
        ("Scene", Image.fromarray(np.dstack([to8(fg), to8(a)]), "RGBA")),
        ("Mist", Image.fromarray(np.dstack([to8(mist_rgb), to8(mist_a)]), "RGBA")),
    ]
    lay = os.path.join(OUT, "layers", NAME)
    os.makedirs(lay, exist_ok=True)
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
    print("built", NAME, "head top", HEAD_TOP)


if __name__ == "__main__":
    main()
