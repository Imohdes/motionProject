"""Double-exposure portrait on the Liqaat background (1200x2000), no text.

The man from the construction scene, without the hard hat, with his career journey
inside his silhouette (university and graduation cap, training workshop, construction
site, the Riyadh skyline), neon identity elements around him.

Sources (source/scenes):
  career_portrait.jpg       the generated double exposure (2048x3072)
  career_portrait_mask.png  its background-removal alpha

The generated background is a smooth gradient, so it is fitted as a polynomial surface:
that gives a soft key where the journey dissolves at the bottom, and lets the colours be
unmixed from the old background before they go on ours.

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

SRC = os.path.join(ROOT, "source", "scenes")
OUT = os.path.join(ROOT, "output", "scenes", "1200x2000")
NAME = "career_journey"
W, H = 1200, 2000
SCALE = 0.45          # portrait size on the canvas
HEAD_TOP = 700        # where the top of his head lands (the worker's visual sat here)
CENTRE_X = 1024       # body centre in the source image
FADE = (1730, 1965)   # bottom fade into the background (canvas px)
ELEMENTS = [  # (sprite, centre x, centre y, scale, opacity), behind him
    ("ph_09", 215, 930, 0.62, 1.0),
    ("id_00", 985, 800, 0.55, 1.0),
    ("id_13", 975, 1185, 0.72, 1.0),
    ("id_12", 140, 1290, 0.5, 0.9),
    ("id_17", 105, 1560, 0.42, 0.9),
    ("id_18", 1110, 1440, 0.48, 0.9),
    ("ph_04", 250, 1520, 0.8, 0.8),
    ("id_04", 1115, 1880, 0.36, 1.0),
]


def fit_background(img, known, degree=3, step=8):
    """Least-squares polynomial surface through the known background pixels."""
    h, w = known.shape
    ys, xs = np.mgrid[0:h:step, 0:w:step]
    k = known[::step, ::step]
    x, y = xs[k] / w, ys[k] / h
    terms = lambda x, y: np.stack([x ** i * y ** j for i in range(degree + 1)  # noqa: E731
                                   for j in range(degree + 1 - i)], -1)
    coef, *_ = np.linalg.lstsq(terms(x, y), img[::step, ::step][k], rcond=None)
    gy, gx = np.mgrid[0:h, 0:w]
    return (terms(gx / w, gy / h).reshape(-1, coef.shape[0]) @ coef).reshape(h, w, 3).astype(np.float32)


def cutout():
    img = load(os.path.join(SRC, "career_portrait.jpg"), "RGB")
    cut = load(os.path.join(SRC, "career_portrait_mask.png"), "L")
    h, w = cut.shape
    yy, xx = np.mgrid[0:h, 0:w]
    # Known background: outside the cut, the band under the journey, the bottom corners.
    known = (cut < 0.02) | (yy > 2880) | ((yy > 2300) & ((xx < 50) | (xx > w - 50)))
    bg = fit_background(img, known)
    diff = np.abs(img - bg).max(-1)
    key = smoothstep(0.025, 0.16, blur(diff, 2.5))
    # Hair and thobe edges from the cut-out; the dissolving lower part from the key.
    lower = smoothstep(1650, 2150, yy.astype(np.float32))
    a = cut * (1 - lower) + np.minimum(cut, key) * lower
    a = np.clip(a, 0, 1).astype(np.float32)
    # Unmix the colours from the fitted background (straight foreground colour).
    fg = np.clip(bg + (img - bg) / np.maximum(a, 0.08)[..., None], 0, 1)
    return fg.astype(np.float32), a


def place(arr, sc, dx, dy):
    m = np.float32([[sc, 0, dx], [0, sc, dy]])
    return cv2.warpAffine(arr, m, (W, H), flags=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def main():
    fg_src, a_src = cutout()
    rows = np.flatnonzero((a_src > 0.5).sum(1) > 20)
    dx = W / 2 - CENTRE_X * SCALE
    dy = HEAD_TOP - rows[0] * SCALE
    fg = np.clip(place(fg_src, SCALE, dx, dy), 0, 1)
    a_full = np.clip(place(a_src, SCALE, dx, dy), 0, 1)
    ys = np.arange(H, dtype=np.float32)[:, None]
    a = a_full * (1 - smoothstep(FADE[0], FADE[1], ys))

    bg = load(os.path.join(BACKGROUNDS, "liqaat_bg_1200x2000.jpg"), "RGB")
    # Light: identity rays from the top, a warm glow behind him, a mint halo around his head.
    r_rgb, r_a = rays_layer(W, H)
    base, _ = over(bg, np.ones((H, W), np.float32), r_rgb, r_a * 0.55)
    base = screen(base, hexrgb("#ffdc96") * blur(a, 70)[..., None], 0.3)
    base = screen(base, hexrgb("#9ff3d2") * blur(a, 180)[..., None], 0.2)
    head = np.zeros((H, W), np.float32)
    cv2.circle(head, (W // 2 + 20, HEAD_TOP + 150), 200, 1.0, -1)
    base = screen(base, hexrgb("#bfffe6") * blur(head, 90)[..., None], 0.35)

    # Mist where the journey dissolves, in the background's own colours.
    under = a_full * smoothstep(FADE[0] - 150, FADE[1], ys)
    mist_a = np.clip(blur(under, 45) * 0.25 + blur(under, 120) * 0.25, 0, 0.32)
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
        ("Portrait", Image.fromarray(np.dstack([to8(fg), to8(a)]), "RGBA")),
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
