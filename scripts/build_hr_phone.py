"""HR phone scene on the Liqaat background (1341x2000), in place of the metro scene. No text.

A floating 3D phone in chrome and warm gold, cards and round buttons around it: a profile
on the screen, a rising chart, a checklist and a five-star candidate card, and HR icons on
the buttons (handshake, team, ID badge, finding a person, organisation chart, star,
briefcase, target, calendar, checklist). No writing anywhere.

Sources (source/scenes):
  hr_phone.jpg         the phone on white (1520x2688)
  hr_phone_alpha.png   its background-removal alpha

The phone is centred in the lower part of the canvas, the top stays free for text. Behind
it a soft warm glow, under it a faded reflection and a little mist in the background's own
colours, and the same identity elements as the other 1341x2000 scene.

    python scripts/build_hr_phone.py
"""
import os
import sys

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
ELEMENTS = [  # (sprite, centre x, centre y, scale, opacity), as in the metro scene
    ("id_05", 1235, 1000, 0.44, 1.0),
    ("ph_09", 110, 930, 0.5, 1.0),
    ("id_04", 100, 1880, 0.38, 1.0),
]


def main():
    img = load(os.path.join(SRC, NAME + ".jpg"), "RGB")
    a_src = load(os.path.join(SRC, NAME + "_alpha.png"), "L")
    fg_src = S.decontaminate(img, a_src)      # no white fringe from the old background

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
