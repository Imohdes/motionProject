"""Floating-island scenes on the Liqaat backgrounds, sky removed, empty space on top for text.

For each scene (placement in SCENES below):
  1. the scene image (source/scenes/<name>.jpg) and its sky mask (<name>_sky.png)
  2. matte: sky removed (mask refined by closed-form matting), the old blue/green gradient
     under the island keyed out, soft fade at the sides
  3. the island is scaled and placed in the lower part of the official background,
     leaving the top free for text
  4. a few graphic elements from the identity PDFs (source/elements)
  5. export: final PNG + JPG, separate PNG layers and a layered PSD

  python scripts/build_scenes.py              # all (the academy only when named)
  python scripts/build_scenes.py metro        # one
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
import layout  # noqa: E402

SCENES_DIR = os.path.join(ROOT, "source", "scenes")
OUT = os.path.join(ROOT, "output", "scenes")

# side_fade / width: how far in from the frame edges the scene fades (px), and the width of
# the soft ellipse around the island (fraction of the image width).
# marks: icons painted out of flat panels (panel polygon inside its frame, x range of the icon).
# source/scenes/<name>_erase.png (optional): parts taken out of the scene (they become sky).
# holes: sky seen through a building (the Kingdom Centre arch), polygons in the scene image.
# island: rough centre x and bottom y of the island in the scene image (px), for the matte.
# centre_x (optional): the scene image's x that lands in the middle of the canvas (else the
#   centre of the island's underside).
# plaza: (y0, y1, top) for a wide plaza instead of an island: the floor is fully visible above
#   source row y0 and gone at y1, and from row `top` down its outline rounds off (an ellipse
#   `width` wide); no island underside is looked for.
# scale: island size on the canvas. The island's underside lands at BOTTOM_AT, so all the
# space above it stays free for text.
# elements: (sprite, centre x, centre y, scale, opacity) on the canvas.
BOTTOM_DEFAULT = 1790  # per scene: bottom_at
# Smooth fade of the scene's lower part into the background: fully visible FADE[0] px above
# the underside, gone FADE[1] px below it (per scene: fade).
FADE_DEFAULT = (280, 30)
SCENES = [
    dict(name="construction_worker", size="1200x2000", people=True, scale=1.0,
         island=(800, 1345),
         elements=[("id_05", 100, 1010, 0.40, 1.0), ("ph_09", 1100, 930, 0.46, 1.0),
                   ("id_04", 1115, 1880, 0.36, 1.0)]),
    dict(name="journey", size="1200x2000", people=True, scale=0.85,
         island=(770, 1470), side_fade=60, width=0.6,
         holes=[[(935, 314), (1016, 314), (1010, 340), (995, 385), (983, 410), (972, 410),
                 (960, 385), (943, 340)]],
         elements=[("id_05", 100, 1010, 0.40, 1.0), ("ph_09", 1100, 930, 0.46, 1.0),
                   ("id_04", 1115, 1880, 0.36, 1.0)]),
    # The academy island, kept for the programmes poster only (the 1200x2000 training scene
    # is now the group of people built by build_training_group.py).
    dict(name="academy", size="1200x2000", people=False, scale=0.8, poster_only=True,
         island=(805, 1385), side_fade=40, width=0.6,
         marks=[([(1272, 926.2), (1385, 919.9), (1385, 961.9), (1272, 968.0)], (1286, 1350))],
         holes=[[(974, 580), (1020, 580), (1012, 612), (1000, 632), (993, 632), (983, 612)]],
         elements=[("id_05", 1100, 930, 0.40, 1.0), ("ph_09", 105, 900, 0.46, 1.0),
                   ("id_04", 90, 1880, 0.36, 1.0)]),
    dict(name="skyline_woman", size="1341x2000", people=True, scale=1.08,
         island=(790, 1295),
         holes=[[(945, 438), (1015, 438), (1000, 505), (982, 540), (975, 540), (960, 505)]],
         elements=[("id_05", 110, 1000, 0.44, 1.0), ("ph_09", 1235, 920, 0.5, 1.0),
                   ("id_04", 1245, 1880, 0.38, 1.0)]),
    dict(name="metro", size="1341x2000", people=False, scale=1.1,
         island=(810, 1305),
         holes=[[(938, 430), (1010, 430), (1000, 495), (985, 535), (975, 535), (957, 495)]],
         elements=[("id_05", 1235, 1000, 0.44, 1.0), ("ph_09", 110, 930, 0.5, 1.0),
                   ("id_04", 100, 1880, 0.38, 1.0)]),
]


def remove_marks(img8, marks):
    """Paint out a small mark (an icon on a sign) from a flat panel. Each mark is the
    polygon of the panel's inside (inside its frame) and the x range of the mark: the
    panel's shading is fitted as a smooth surface and laid over the mark, never over the
    frame."""
    out = img8.astype(np.float32)
    lab = cv2.cvtColor(img8, cv2.COLOR_RGB2LAB).astype(np.float32)
    h, w = img8.shape[:2]
    for panel_poly, (mx0, mx1) in marks:
        inside = np.zeros((h, w), np.uint8)
        cv2.fillPoly(inside, [np.int32(np.round(np.array(panel_poly) * 16))], 1, shift=4)
        ys, xs = np.nonzero(inside)
        ref = np.median(lab[ys, xs], axis=0)
        dist = np.sqrt(((lab - ref) ** 2).sum(-1))
        band = np.zeros_like(inside)
        band[:, mx0:mx1] = 1
        mark = (inside & band & (dist > 12)).astype(np.uint8)
        mark = cv2.dilate(mark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) & inside
        clean = (inside == 1) & (mark == 0) & (dist < 12)
        yy, xx = np.nonzero(clean)
        def feats(y, x):
            y, x = y / h, x / w
            return np.stack([np.ones_like(x), x, y, x * y, y * y, x * x], -1)
        coef = np.linalg.lstsq(feats(yy.astype(np.float64), xx.astype(np.float64)),
                               out[yy, xx].astype(np.float64), rcond=None)[0]
        my, mx = np.nonzero(mark)
        y0, y1, x0, x1 = my.min() - 3, my.max() + 4, mx.min() - 3, mx.max() + 4
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float64)
        panel = (feats(gy, gx) @ coef).astype(np.float32)
        # a touch of grain so the fill is not too smooth
        panel += np.random.default_rng(1).normal(0, 1.2, panel.shape[:2] + (1,)).astype(np.float32)
        wgt = (blur(mark.astype(np.float32), 1.2) * inside)[y0:y1, x0:x1, None]
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - wgt) + panel * wgt
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def clean_sky(sky):
    """SAM masks carry a few px of junk on the frame border; the top is always sky."""
    sky = sky.copy()
    sky[:16] = 1
    sky[:, :8] = sky[:, 8:9]
    sky[:, -8:] = sky[:, -9:-8]
    # Drop tiny non-sky specks (bits of cloud).
    solid = (sky < 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 5000:
            sky[lab == i] = 1
    return sky


def island_body(img):
    """The island itself is busy (trees, roads, rocks); the old gradient and fog under it
    are smooth. Texture finds the island's underside."""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    m = blur(g, 4)
    sd = np.sqrt(np.clip(blur(g * g, 4) - m * m, 0, None))
    d = blur(sd, 6) / 0.06
    body = (smoothstep(0.35, 0.8, d) > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))
    body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, k)
    # Fill holes (smooth fog pockets inside the island).
    h, w = body.shape
    ff = body.copy()
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, h - 1), 1)
    body = body | (1 - ff)
    body = cv2.morphologyEx(body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(body, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 20000:
            body[lab == i] = 0
    return blur(body.astype(np.float32), 7)


def sky_matte(img, sky, holes, erase=None):
    """Closed-form matting on a trimap built from the (loose) SAM sky mask."""
    from pymatting import estimate_alpha_cf
    non = (sky < 0.5).astype(np.uint8)
    if erase is not None:  # parts taken out of the scene become sky
        non[erase] = 0
    for poly in holes:
        cv2.fillPoly(non, [np.int32(poly)], 0)
    ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))
    tri = np.full(non.shape, 0.5)
    tri[cv2.erode(non, ell(31)) == 1] = 1
    tri[cv2.erode(1 - non, ell(15)) == 1] = 0
    for poly in holes:  # the arch: definite sky in the middle, edges left to the matting
        m = np.zeros_like(non)
        cv2.fillPoly(m, [np.int32(poly)], 1)
        tri[cv2.dilate(m, ell(13)) == 1] = 0.5
        tri[cv2.erode(m, ell(9)) == 1] = 0
    if erase is not None:
        tri[erase] = 0
    rows = np.flatnonzero((tri == 0.5).any(axis=1))
    y0, y1 = max(0, rows[0] - 20), min(tri.shape[0], rows[-1] + 20)
    a = tri.copy()
    a[y0:y1] = estimate_alpha_cf(img[y0:y1].astype(np.float64), tri[y0:y1])
    return np.clip(a, 0, 1).astype(np.float32)


def matte(img, sky, island, holes=(), side_fade=260, width=0.5, erase=None, plaza=None):
    h, w = sky.shape
    cx, bottom = island
    obj = sky_matte(img, clean_sky(sky), holes, erase)

    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    sides = smoothstep(0, side_fade, xs) * smoothstep(0, side_fade, w - xs)
    if plaza:  # a wide plaza, not an island: its floor fades out evenly towards the bottom,
        # and from row plaza[2] down its outline rounds off like an island's
        y0, y1, top = plaza
        ell = ((xs - cx) / (w * width)) ** 2 + np.clip((ys - top) / (y1 - top), 0, None) ** 2
        a = obj * sides * (1 - smoothstep(y0, y1, ys)) * (1 - smoothstep(0.55, 1.0, ell))
        return np.clip(a, 0, 1).astype(np.float32)
    # Below the horizon only the island body stays (the old gradient and fog go).
    band = smoothstep(bottom - 430, bottom - 250, ys)
    low = (1 - band) + band * island_body(img)
    ell = ((xs - cx) / (w * width)) ** 2 + np.clip((ys - (bottom - 330)) / 420, 0, None) ** 2
    shape = 1 - smoothstep(0.75, 1.0, ell)
    a = obj * low * sides * shape
    return np.clip(a, 0, 1).astype(np.float32)


def decontaminate(img, a):
    """Pull the old sky/gradient colour out of the soft edge pixels."""
    from pymatting import estimate_foreground_ml
    fg = estimate_foreground_ml(img.astype(np.float64), a.astype(np.float64))
    return np.clip(fg, 0, 1).astype(np.float32)


def place(arr, scale, dx, dy, w, h):
    sh, sw = arr.shape[:2]
    m = np.float32([[scale, 0, dx], [0, scale, dy]])
    return cv2.warpAffine(arr, m, (w, h), flags=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def cutout(s):
    """The scene cut out of its sky, at the scene image's own size: (colour, alpha)."""
    name = s["name"]
    img = load(os.path.join(SCENES_DIR, name + ".jpg"), "RGB")
    if s.get("marks"):
        img = remove_marks(to8(img), s["marks"]).astype(np.float32) / 255
    sky = load(os.path.join(SCENES_DIR, name + "_sky.png"), "L")
    erase = None
    erase_path = os.path.join(SCENES_DIR, name + "_erase.png")
    if os.path.exists(erase_path):
        erase = load(erase_path, "L") > 0.5
    a_src = matte(img, sky, s["island"], s.get("holes", ()),
                  s.get("side_fade", 260), s.get("width", 0.5), erase, s.get("plaza"))
    return decontaminate(img, a_src), a_src


def build(s):
    name, size = s["name"], layout.SIZES[s["size"]]
    w, h = size["w"], size["h"]
    bg = load(os.path.join(BACKGROUNDS, size["background"]), "RGB")
    rng = np.random.default_rng(sum(name.encode()))
    fg_src, a_src = cutout(s)
    BOTTOM_AT = s.get("bottom_at", BOTTOM_DEFAULT)
    FADE = s.get("fade", FADE_DEFAULT)

    # Island centre and underside, measured on the matte.
    solid = a_src > 0.5
    rows = np.flatnonzero(solid.sum(axis=1) > 40)
    bot_src = rows[-1]
    cols = np.flatnonzero(solid[bot_src - 260:bot_src - 40].any(axis=0))
    cx_src = s.get("centre_x", (cols[0] + cols[-1]) / 2)
    sc = s["scale"]
    dx = w / 2 - cx_src * sc
    dy = BOTTOM_AT - bot_src * sc
    fg = np.clip(place(fg_src, sc, dx, dy, w, h), 0, 1)
    a_full = np.clip(place(a_src, sc, dx, dy, w, h), 0, 1)
    ys = np.arange(h, dtype=np.float32)[:, None]
    a = a_full * (1 - smoothstep(BOTTOM_AT - FADE[0], BOTTOM_AT + FADE[1], ys))

    # Soft light behind the island so it sits in the scene.
    base = screen(bg, hexrgb("#ffdc96") * blur(a, 60)[..., None], 0.22)
    base = screen(base, hexrgb("#9ff3d2") * blur(a, 160)[..., None], 0.14)

    # Mist under the island in the background's own colours (as in the references).
    under = a_full * smoothstep(BOTTOM_AT - 300, BOTTOM_AT - 40, ys)
    mist_a = np.clip(blur(under, 40) * 0.35 + blur(under, 110) * 0.35, 0, 0.45)
    mist_a = (mist_a * (1 - smoothstep(BOTTOM_AT - 120, BOTTOM_AT + 200, ys))).astype(np.float32)
    mist_rgb = (blur(bg, 60) * 0.65 + 0.35).astype(np.float32)

    el_rgb, el_a = sprite_layer(w, h, s["elements"])
    comp, comp_a = over(base, np.ones((h, w), np.float32), el_rgb, el_a)
    comp, comp_a = over(comp, comp_a, fg, a)
    comp, comp_a = over(comp, comp_a, mist_rgb, mist_a)
    comp = np.clip(comp + rng.normal(0, 0.007, (h, w, 1)).astype(np.float32), 0, 1)

    out_dir = os.path.join(OUT, s["size"])
    lay = os.path.join(out_dir, "layers", name)
    os.makedirs(lay, exist_ok=True)
    stem = f"{name}_liqaat_{s['size']}"
    final = Image.fromarray(to8(comp))
    final.save(os.path.join(out_dir, stem + ".png"), optimize=True)
    final.save(os.path.join(out_dir, stem + ".jpg"), quality=95, subsampling=0)

    layers = [
        ("Background", Image.fromarray(to8(base)).convert("RGBA")),
        ("Elements", Image.fromarray(np.dstack([to8(el_rgb), to8(el_a)]), "RGBA")),
        ("Scene", Image.fromarray(np.dstack([to8(fg), to8(a)]), "RGBA")),
        ("Mist", Image.fromarray(np.dstack([to8(mist_rgb), to8(mist_a)]), "RGBA")),
    ]
    for i, (label, im) in enumerate(layers, 1):
        im.save(os.path.join(lay, f"{i}_{label.lower()}.png"), optimize=True)
    try:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
        psd = PSDImage.new("RGB", (w, h))
        for label, im in layers:
            psd.append(PixelLayer.frompil(im, psd, label))
        psd.save(os.path.join(out_dir, stem + "_layers.psd"))
    except Exception as e:  # PSD is a bonus; PNG layers are always written
        print("PSD export skipped:", e)
    print("built", name, s["size"], "content top", round(dy + rows[0] * sc))


def main():
    only = sys.argv[1:]
    for s in SCENES:
        if only and not any(s["name"].startswith(o) for o in only):
            continue
        if s.get("poster_only") and not only:
            continue
        build(s)


if __name__ == "__main__":
    main()
