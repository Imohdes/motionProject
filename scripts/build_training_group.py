"""Training scene on the Liqaat background (1200x2000), no text.

One group with depth, in front of each other: the welding trainer guiding a trainee at the
table (front, centre), the man in a wheelchair smiling at his phone (left) and the woman
opening the door of her car (behind, right). The three photos were cut out unchanged, laid
out with depth, and relit as one photograph: orange rim light from the left, teal and
green from the right, haze, a glossy floor, welding sparks, a few training panels (progress
charts, a certificate) and a safety mask and tools on the floor, towers far behind, out of
focus.

Sources (source/scenes):
  training.jpg          the relit group (1600x2000)
  training_people.png   background-removal alpha of the people, the table and the car

The photograph is laid on the background a little narrower than the canvas: the room
around them fades into the background at the top, the sides and the bottom, and the floor
is kept light, while the people and the car stay whole. The car's badge is painted out.

    python scripts/build_training_group.py
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build import BACKGROUNDS, blur, load, over, smoothstep, sprite_layer, to8  # noqa: E402
import build_scenes as S  # noqa: E402

SRC = os.path.join(ROOT, "source", "scenes")
OUT = os.path.join(ROOT, "output", "scenes", "1200x2000")
NAME = "training"
W, H = 1200, 2000
SCALE = 0.69                     # 1600 px wide source -> 1104 px, a margin on both sides
ROOM_TOP = (720, 1060)           # the room fades in between these canvas rows
ROOM_BOTTOM = (1790, 2000)       # and out into the background at the bottom
FLOOR = (1470, 1640, 0.68)       # the floor lightens between these rows, losing this much
LOGO = [(1502, 1181, 9, 10),     # the car's badge on the boot (source px: centre, half-axes)
        (1541, 1183, 10, 5)]     # and its model lettering
SIDE = 150                       # side fade of the room (canvas px)
ELEMENTS = [  # (sprite, centre x, centre y, scale, opacity)
    ("id_05", 1095, 820, 0.40, 1.0),
    ("ph_09", 110, 860, 0.46, 1.0),
    ("id_04", 90, 1880, 0.36, 1.0),
]


def main():
    img = load(os.path.join(SRC, NAME + ".jpg"), "RGB")
    # No car brand: paint the badge and lettering out of the boot.
    hole = np.zeros(img.shape[:2], np.uint8)
    for x, y, ax, ay in LOGO:
        cv2.ellipse(hole, (x, y), (ax, ay), 0, 0, 360, 1, -1)
    img = cv2.inpaint(to8(img), hole, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    people = load(os.path.join(SRC, NAME + "_people.png"), "L")
    sw, sh = img.shape[1] * SCALE, img.shape[0] * SCALE
    dx, dy = (W - sw) / 2, H - sh
    rgb = np.clip(S.place(img, SCALE, dx, dy, W, H), 0, 1)
    p = np.clip(S.place(people, SCALE, dx, dy, W, H), 0, 1)

    ys = np.arange(H, dtype=np.float32)[:, None]
    xs = np.arange(W, dtype=np.float32)[None, :]
    floor = 1 - FLOOR[2] * smoothstep(FLOOR[0], FLOOR[1], ys)
    room = (smoothstep(*ROOM_TOP, ys) * (1 - smoothstep(*ROOM_BOTTOM, ys)) * floor
            * smoothstep(dx, dx + SIDE, xs) * smoothstep(dx + sw, dx + sw - SIDE, xs))
    # The people and the car stay whole, apart from the very bottom.
    keep = blur(p, 2) * (1 - smoothstep(1900, 2000, ys))
    a = np.clip(np.maximum(room, keep), 0, 1).astype(np.float32)

    bg = load(os.path.join(BACKGROUNDS, "liqaat_bg_1200x2000.jpg"), "RGB")
    el_rgb, el_a = sprite_layer(W, H, ELEMENTS)
    comp, comp_a = over(bg, np.ones((H, W), np.float32), el_rgb, el_a)
    comp, comp_a = over(comp, comp_a, rgb, a)
    rng = np.random.default_rng(31)
    comp = np.clip(comp + rng.normal(0, 0.006, (H, W, 1)).astype(np.float32), 0, 1)

    os.makedirs(OUT, exist_ok=True)
    stem = os.path.join(OUT, NAME + "_liqaat_1200x2000")
    final = Image.fromarray(to8(comp))
    final.save(stem + ".png", optimize=True)
    final.save(stem + ".jpg", quality=95, subsampling=0)

    layers = [
        ("Background", Image.fromarray(to8(bg)).convert("RGBA")),
        ("Elements", Image.fromarray(np.dstack([to8(el_rgb), to8(el_a)]), "RGBA")),
        ("Scene", Image.fromarray(np.dstack([to8(rgb), to8(a)]), "RGBA")),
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
    print("built", NAME, "scene top", round(dy))


if __name__ == "__main__":
    main()
