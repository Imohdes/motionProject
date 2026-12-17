"""Rebuild the four people photos in the Liqaat Al-Qassim 26 identity.

For each photo (placement in scripts/layout.py):
  1. person mask (source/masks, made by scripts/make_masks.py; recreated if missing)
  2. clean cut-out: old background colour removed from the edges, soft fade where the
     old ribbons crossed the bodies. The people are not resized or recoloured.
  3. the official Liqaat background for the canvas size (source/background), used as is
  4. light rays and graphic elements cut from the identity PDFs (source/elements)
  5. composite: warm glow behind the people, edge light, haze, grain
  6. export: final PNG + JPG, separate PNG layers and a layered PSD

  python scripts/build.py            # all four
  python scripts/build.py 03         # one
"""
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import layout  # noqa: E402

SRC = os.path.join(ROOT, "source", "people")
MASKS = os.path.join(ROOT, "source", "masks")
BACKGROUNDS = os.path.join(ROOT, "source", "background")
ELEMENTS = os.path.join(ROOT, "source", "elements")
OUT = os.path.join(ROOT, "output")


def blur(a, sigma):
    return cv2.GaussianBlur(a, (0, 0), sigma)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def screen(base, layer, amount):
    return base + (1 - base) * layer * amount


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def load(path, mode="RGBA"):
    return np.asarray(Image.open(path).convert(mode), np.float32) / 255


def to8(x):
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def over(dst_rgb, dst_a, src_rgb, src_a):
    """Porter-Duff 'over' on straight-alpha layers."""
    out_a = src_a + dst_a * (1 - src_a)
    num = src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]
    out_rgb = np.where(out_a[..., None] > 1e-6, num / np.maximum(out_a, 1e-6)[..., None], 0)
    return out_rgb, out_a


def sprite_layer(w, h, items):
    """Place element sprites (centre, scale, opacity) on a transparent layer."""
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    for name, cx, cy, scale, opacity in items:
        sp = load(os.path.join(ELEMENTS, name + ".png"))
        sh, sw = sp.shape[:2]
        nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
        interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
        sp = np.clip(cv2.resize(sp, (nw, nh), interpolation=interp), 0, 1)
        x0, y0 = round(cx - nw / 2), round(cy - nh / 2)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(w, x0 + nw), min(h, y0 + nh)
        if xa >= xb or ya >= yb:
            continue
        piece = sp[ya - y0:yb - y0, xa - x0:xb - x0]
        r, al = over(rgb[ya:yb, xa:xb], a[ya:yb, xa:xb], piece[..., :3], piece[..., 3] * opacity)
        rgb[ya:yb, xa:xb], a[ya:yb, xa:xb] = r, al
    return rgb, a


def rays_layer(w, h):
    name, opacity = layout.RAYS
    sp = load(os.path.join(ELEMENTS, name + ".png"))
    scale = w / sp.shape[1]
    nh = round(sp.shape[0] * scale)
    sp = np.clip(cv2.resize(sp, (w, nh), interpolation=cv2.INTER_AREA), 0, 1)
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    n = min(h, nh)
    rgb[:n], a[:n] = sp[:n, :, :3], sp[:n, :, 3] * opacity
    return rgb, a


def shift_x(arr, dx, w):
    """Move a source-canvas layer horizontally onto a canvas of width w (no scaling)."""
    h = arr.shape[0]
    out = np.zeros((h, w) + arr.shape[2:], arr.dtype)
    sx0, dx0 = max(0, -dx), max(0, dx)
    n = min(arr.shape[1] - sx0, w - dx0)
    out[:, dx0:dx0 + n] = arr[:, sx0:sx0 + n]
    return out


def get_mask(name):
    path = os.path.join(MASKS, name + ".png")
    if not os.path.exists(path):
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "make_masks.py"), name[:2]],
                       check=True)
    return np.asarray(Image.open(path).convert("L"), np.float32) / 255


def estimate_foreground(img, a):
    """Remove the old background (black + ribbons) from semi-transparent edge pixels."""
    inv = 1 - a
    bg = blur(img * inv[..., None], 5) / (blur(inv, 5)[..., None] + 1e-4)
    fg = (img - inv[..., None] * bg) / np.maximum(a, 0.08)[..., None]
    fg = np.clip(fg, 0, 1)
    # Very thin edges: borrow colour from just inside the silhouette.
    core = (a > 0.97).astype(np.float32)
    inside = blur(img * core[..., None], 3) / (blur(core, 3)[..., None] + 1e-4)
    w = smoothstep(0.08, 0.6, a)[..., None]
    return fg * w + np.clip(inside, 0, 1) * (1 - w)


def soften_bottom(a):
    """Fade the people out where the old ribbons cut through them (and at the frame bottom)."""
    h, w = a.shape
    solid = a > 0.5
    rows = np.arange(h, dtype=np.float32)[:, None]
    bottom = np.full(w, -1, np.float32)
    has = solid.any(axis=0)
    rev = solid[::-1]
    bottom[has] = h - 1 - rev.argmax(axis=0)[has]
    # Smooth the bottom line so the fade follows the curve, not every pixel.
    b = bottom.copy()
    b[~has] = np.interp(np.flatnonzero(~has), np.flatnonzero(has), bottom[has]) if has.any() else h
    b = cv2.GaussianBlur(b[None, :], (0, 0), 40)[0]
    b = np.minimum(b, bottom.clip(0) + 0)  # never fade below the real cut
    dist = b[None, :] - rows  # >0 above the bottom line
    fade = smoothstep(0, 230, dist)
    soft_a = blur(a, 4)
    a2 = a * fade
    # Slightly softer silhouette near the bottom line only.
    near = 1 - smoothstep(0, 260, dist)
    a2 = a2 * (1 - near) + np.minimum(soft_a, 1) * fade * near
    return np.clip(a2, 0, 1), fade


def edge_light(fg, a, bgimg):
    """Light the silhouette edges from the scene. The people themselves are not recoloured."""
    out = fg.copy()
    ab = blur(a, 3)
    shift = 7
    left_edge = np.clip(ab - np.roll(ab, shift, axis=1), 0, 1)   # edges facing left
    right_edge = np.clip(ab - np.roll(ab, -shift, axis=1), 0, 1)  # edges facing right
    rim_l = blur(left_edge, 2)[..., None] * a[..., None]
    rim_r = blur(right_edge, 2)[..., None] * a[..., None]
    out = screen(out, hexrgb("#ffb565") * rim_l, 0.3)
    out = screen(out, hexrgb("#8affe3") * rim_r, 0.28)
    # Light wrap: background light bleeding over the silhouette edge.
    wrap = (blur(1 - a, 5) * a)[..., None]
    out = screen(out, blur(bgimg, 14) * wrap, 0.15)
    return np.clip(out, 0, 1)


def haze_layer(bgimg, fade, a_orig):
    """Mist in the background's own colours where the people dissolve (front layer)."""
    h, w = fade.shape
    ys = np.arange(h, dtype=np.float32)[:, None]
    col = blur(bgimg, 90)
    col = col * 0.82 + 0.18  # a lighter, airy version of the gradient
    dissolved = a_orig * (1 - fade)
    mist = blur(dissolved, 50) * 0.3 + blur(dissolved, 140) * 0.22
    band = smoothstep(h - 320, h, ys) * 0.22
    dens = np.clip(np.maximum(mist, band), 0, 0.6).astype(np.float32)
    return col.astype(np.float32), dens


def halo(a, bgimg):
    """Warm backlight behind the people, as in the identity's photo treatment."""
    glow_w = blur(a, 45)[..., None]
    glow_mint = blur(a, 130)[..., None]
    out = screen(bgimg, hexrgb("#ffdc96") * glow_w, 0.3)
    out = screen(out, hexrgb("#9ff3d2") * glow_mint, 0.12)
    return out


def build(v):
    name, size = v["name"], layout.SIZES[v["size"]]
    w, h = size["w"], size["h"]
    bg = load(os.path.join(BACKGROUNDS, size["background"]), "RGB")
    assert bg.shape[:2] == (h, w), (bg.shape, w, h)
    rng = np.random.default_rng(sum(name.encode()))  # same grain on every run

    img = load(os.path.join(SRC, name + ".jpg"), "RGB")
    a0 = get_mask(name)
    fg = estimate_foreground(img, a0)
    a, fade = soften_bottom(a0)
    # Onto the canvas: horizontal shift only, people keep their size.
    dx = v["dx"]
    if dx == "center":
        xs = np.flatnonzero((a0 > 0.5).any(axis=0))
        dx = round(w / 2 - (xs[0] + xs[-1]) / 2)
    fg, a, a0, fade = (shift_x(x, dx, w) for x in (fg, a, a0, fade))
    assert a0[:, :1].max() < 0.02 and a0[:, -1:].max() < 0.02, "person cut by the canvas edge"

    base = halo(a, bg)
    ray_rgb, ray_a = rays_layer(w, h)
    el_rgb, el_a = sprite_layer(w, h, v["elements"])

    comp, comp_a = over(base, np.ones((h, w), np.float32), ray_rgb, ray_a)
    comp, comp_a = over(comp, comp_a, el_rgb, el_a)
    people = edge_light(fg, a, comp)
    comp, comp_a = over(comp, comp_a, people, a)
    hz_col, hz_a = haze_layer(bg, fade, a0)
    comp, comp_a = over(comp, comp_a, hz_col, hz_a)
    comp = np.clip(comp + rng.normal(0, 0.008, (h, w, 1)).astype(np.float32), 0, 1)

    # ---- exports ----
    out_dir = os.path.join(OUT, v["size"])
    lay = os.path.join(out_dir, "layers", name)
    os.makedirs(lay, exist_ok=True)
    final = Image.fromarray(to8(comp))
    final.save(os.path.join(out_dir, f"{name}_liqaat_{v['size']}.png"), optimize=True)
    final.save(os.path.join(out_dir, f"{name}_liqaat_{v['size']}.jpg"), quality=95, subsampling=0)

    layers = [
        ("Background", Image.fromarray(to8(base)).convert("RGBA")),
        ("Light rays", Image.fromarray(np.dstack([to8(ray_rgb), to8(ray_a)]), "RGBA")),
        ("Elements", Image.fromarray(np.dstack([to8(el_rgb), to8(el_a)]), "RGBA")),
        ("People", Image.fromarray(np.dstack([to8(people), to8(a)]), "RGBA")),
        ("Haze", Image.fromarray(np.dstack([to8(hz_col), to8(hz_a)]), "RGBA")),
    ]
    for i, (label, im) in enumerate(layers, 1):
        im.save(os.path.join(lay, f"{i}_{label.lower().replace(' ', '_')}.png"), optimize=True)
    try:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
        psd = PSDImage.new("RGB", (w, h))
        for label, im in layers:
            psd.append(PixelLayer.frompil(im, psd, label))
        psd.save(os.path.join(out_dir, f"{name}_liqaat_{v['size']}_layers.psd"))
    except Exception as e:  # PSD is a bonus; PNG layers are always written
        print("PSD export skipped:", e)
    print("built", name, v["size"])


def main():
    only = sys.argv[1:]
    for v in layout.VARIANTS:
        if only and not any(v["name"].startswith(o) for o in only):
            continue
        build(v)


if __name__ == "__main__":
    main()
