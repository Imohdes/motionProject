"""Cut-out assets for the pavilion posters (scripts/build_posters.py).

Writes to build/posters/assets/:
  <scene>_cut.png   the island scenes cut out of their sky, at the scene image's size
  hands_cut.png     the hands holding the metro island (source/posters/hands.jpg)
  icons/<name>.png  the eight 3D icons, split from source/posters/icons_sheet.png
  info.json         per cut-out: content box, island centre and underside (px)

  python scripts/poster_assets.py
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_scenes as S  # noqa: E402

POSTERS = os.path.join(ROOT, "source", "posters")
OUT = os.path.join(ROOT, "build", "posters", "assets")

# The sheet is a 4 x 2 grid (left to right, top to bottom).
ICON_NAMES = [["compass", "hardhat", "laptop", "gradcap"],
              ["puzzle", "wallet", "rocket", "jobsearch"]]


def save_rgba(path, rgb, a):
    Image.fromarray(np.dstack([S.to8(rgb), S.to8(a)]), "RGBA").save(path, optimize=True)


def measure(a):
    solid = a > 0.5
    rows = np.flatnonzero(solid.sum(axis=1) > 40)
    cols = np.flatnonzero(solid.any(axis=0))
    bot = int(rows[-1])
    band = np.flatnonzero(solid[max(0, bot - 260):bot - 40].any(axis=0))
    return dict(top=int(rows[0]), bottom=bot, left=int(cols[0]), right=int(cols[-1]),
                cx=float((band[0] + band[-1]) / 2), w=a.shape[1], h=a.shape[0])


def icons():
    sheet = np.asarray(Image.open(os.path.join(POSTERS, "icons_sheet.png")).convert("RGBA"))
    a = sheet[..., 3]
    h, w = a.shape
    os.makedirs(os.path.join(OUT, "icons"), exist_ok=True)
    for r, row in enumerate(ICON_NAMES):
        for c, name in enumerate(row):
            cell = sheet[r * h // 2:(r + 1) * h // 2, c * w // 4:(c + 1) * w // 4]
            ys, xs = np.nonzero(cell[..., 3] > 8)
            pad = 6
            y0, y1 = max(0, ys.min() - pad), min(cell.shape[0], ys.max() + pad)
            x0, x1 = max(0, xs.min() - pad), min(cell.shape[1], xs.max() + pad)
            Image.fromarray(cell[y0:y1, x0:x1]).save(os.path.join(OUT, "icons", name + ".png"))


def hands():
    """Hands from the background removal, island from the sky matte, joined."""
    img = S.load(os.path.join(POSTERS, "hands.jpg"), "RGB")
    sky = S.load(os.path.join(POSTERS, "hands_sky.png"), "L")
    hand_a = S.load(os.path.join(POSTERS, "hands_mask.png"), "L")
    h, w = sky.shape
    k = h / 2000  # the matte's distances are tuned for 2000 px tall scenes
    small = lambda x: cv2.resize(x, (round(w / k), 2000), interpolation=cv2.INTER_AREA)
    island_a = S.matte(small(img), small(sky), island=(w / k / 2, 1150), side_fade=120, width=0.55)
    island_a = cv2.resize(island_a, (w, h), interpolation=cv2.INTER_CUBIC)
    a = np.clip(np.maximum(island_a, hand_a), 0, 1)
    fg = S.decontaminate(img, a)
    return fg, a


def main():
    """All assets, or only the scenes named on the command line (info.json is updated)."""
    only = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    info_path = os.path.join(OUT, "info.json")
    info = {}
    if only and os.path.exists(info_path):
        with open(info_path) as f:
            info = json.load(f)
    if not only:
        icons()
    for s in S.SCENES:
        if only and s["name"] not in only:
            continue
        fg, a = S.cutout(s)
        save_rgba(os.path.join(OUT, s["name"] + "_cut.png"), fg, a)
        info[s["name"]] = measure(a)
        print("cut", s["name"])
    if not only or "hands" in only:
        fg, a = hands()
        save_rgba(os.path.join(OUT, "hands_cut.png"), fg, a)
        info["hands"] = measure(a)
    with open(info_path, "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
