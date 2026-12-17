"""Rebuild the four people photos in the Liqaat Al-Qassim 26 identity.

Steps for each photo:
  1. person mask (source/masks, made by scripts/make_masks.py; recreated if missing)
  2. clean cut-out: background colour removed from the edges, soft fade where the
     old ribbons crossed the bodies
  3. Liqaat background and front elements (scripts/liqaat_svg.py, rendered by Chromium)
  4. composite: halo, two-tone rim light, light wrap, haze, grain
  5. export: final PNG + JPG, separate layers (PNG) and a layered PSD

Run with the venv that has numpy, opencv-python-headless, pillow, psd-tools (and rembg):
  python scripts/build.py
"""
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import liqaat_svg as L  # noqa: E402

SRC = os.path.join(ROOT, "source", "people")
MASKS = os.path.join(ROOT, "source", "masks")
OUT = os.path.join(ROOT, "output")
BUILD = os.path.join(ROOT, "build")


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


def grade_people(fg, a, bgimg):
    """Bring the people into the scene's light without changing who they are."""
    lum = (fg @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    shadow_tint = hexrgb("#0d3d57")
    high_tint = hexrgb("#fff0d4")
    s = (1 - smoothstep(0.0, 0.45, lum))
    hgh = smoothstep(0.55, 1.0, lum)
    out = fg * (1 - 0.14 * s) + shadow_tint * 0.14 * s
    out = out * (1 - 0.08 * hgh) + high_tint * 0.08 * hgh
    # Bounce light from the environment.
    env = blur(bgimg, 60)
    out = out * 0.93 + out * env * 0.12 + env * 0.03
    # Two-tone rim light: warm from the orange (left), mint-cyan from the green (right).
    ab = blur(a, 3)
    shift = 7
    left_edge = np.clip(ab - np.roll(ab, shift, axis=1), 0, 1)   # edges facing left
    right_edge = np.clip(ab - np.roll(ab, -shift, axis=1), 0, 1)  # edges facing right
    top_edge = np.clip(ab - np.roll(ab, shift, axis=0), 0, 1)
    rim_l = blur(left_edge, 2)[..., None] * a[..., None]
    rim_r = blur(right_edge, 2)[..., None] * a[..., None]
    rim_t = blur(top_edge, 2)[..., None] * a[..., None]
    out = screen(out, hexrgb("#ffb565") * rim_l, 0.42)
    out = screen(out, hexrgb("#8affe3") * rim_r, 0.38)
    out = screen(out, hexrgb("#fff2c2") * rim_t, 0.12)
    # Light wrap: background light bleeding over the silhouette edge.
    wrap = (blur(1 - a, 5) * a)[..., None]
    out = screen(out, blur(bgimg, 14) * wrap, 0.2)
    return np.clip(out, 0, 1)


def haze_layer(bgimg, fade, a_orig):
    """Mist in the background's own colours where the people dissolve (front layer)."""
    h, w = fade.shape
    ys = np.arange(h, dtype=np.float32)[:, None]
    col = blur(bgimg, 90)
    col = col * 0.78 + 0.22  # a lighter, airy version of the gradient
    dissolved = a_orig * (1 - fade)
    mist = blur(dissolved, 50) * 0.38 + blur(dissolved, 140) * 0.3
    band = smoothstep(h - 320, h, ys) * 0.3
    dens = np.clip(np.maximum(mist, band), 0, 0.6).astype(np.float32)
    return col.astype(np.float32), dens


def halo(a, bgimg):
    glow_w = blur(a, 40)[..., None]
    glow_mint = blur(a, 130)[..., None]
    out = screen(bgimg, hexrgb("#ffe2a0") * glow_w, 0.35)
    out = screen(out, hexrgb("#9ff3d2") * glow_mint, 0.35)
    return out


def load_rgba(path):
    im = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
    return im[..., :3], im[..., 3]


def to8(x):
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def build(name, v, rng):
    img = np.asarray(Image.open(os.path.join(SRC, name + ".jpg")).convert("RGB"), np.float32) / 255
    h, w = img.shape[:2]
    assert (w, h) == (L.W, L.H), (w, h)
    a0 = get_mask(name)

    os.makedirs(BUILD, exist_ok=True)
    back_svg = os.path.join(BUILD, name + "_back.svg")
    front_svg = os.path.join(BUILD, name + "_front.svg")
    back_png = os.path.join(BUILD, name + "_back.png")
    front_png = os.path.join(BUILD, name + "_front.png")
    open(back_svg, "w").write(L.back_svg(v))
    open(front_svg, "w").write(L.front_svg(v))
    subprocess.run(["node", os.path.join(ROOT, "scripts", "render_svg.js"),
                    back_svg, back_png, front_svg, front_png], check=True)
    bg, _ = load_rgba(back_png)
    fr_rgb, fr_a = load_rgba(front_png)

    fg = estimate_foreground(img, a0)
    a, fade = soften_bottom(a0)
    people = grade_people(fg, a, bg)

    # Background with the halo behind the people.
    bg_halo = halo(a, bg)

    comp = bg_halo * (1 - a[..., None]) + people * a[..., None]
    hz_col, hz_a = haze_layer(bg, fade, a0)
    comp = comp * (1 - hz_a[..., None]) + hz_col * hz_a[..., None]
    comp = comp * (1 - fr_a[..., None]) + fr_rgb * fr_a[..., None]

    # Fine grain to unify photo and graphics and avoid banding.
    grain = rng.normal(0, 0.012, (h, w, 1)).astype(np.float32)
    comp = np.clip(comp + grain, 0, 1)

    # ---- exports ----
    os.makedirs(OUT, exist_ok=True)
    lay = os.path.join(OUT, "layers", name)
    os.makedirs(lay, exist_ok=True)
    final = Image.fromarray(to8(comp))
    final.save(os.path.join(OUT, name + "_liqaat.png"), optimize=True)
    final.save(os.path.join(OUT, name + "_liqaat.jpg"), quality=95, subsampling=0)

    bg_img = Image.fromarray(to8(bg_halo))
    people_img = Image.fromarray(np.dstack([to8(people), to8(a)]), "RGBA")
    haze_img = Image.fromarray(np.dstack([to8(hz_col), to8(hz_a)]), "RGBA")
    front_img = Image.fromarray(np.dstack([to8(fr_rgb), to8(fr_a)]), "RGBA")
    bg_img.save(os.path.join(lay, "1_background.png"), optimize=True)
    people_img.save(os.path.join(lay, "2_people.png"), optimize=True)
    haze_img.save(os.path.join(lay, "3_haze.png"), optimize=True)
    front_img.save(os.path.join(lay, "4_front_elements.png"), optimize=True)

    try:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
        psd = PSDImage.new("RGB", (w, h))
        for im, label in [(bg_img.convert("RGBA"), "Background"), (people_img, "People"),
                          (haze_img, "Haze"), (front_img, "Front elements")]:
            psd.append(PixelLayer.frompil(im, psd, label))
        psd.save(os.path.join(OUT, name + "_liqaat_layers.psd"))
    except Exception as e:  # PSD is a bonus; PNG layers are always written
        print("PSD export skipped:", e)
    print("built", name)


def main():
    only = sys.argv[1:]
    for name, v in L.VARIANTS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        build(name, v, np.random.default_rng(sum(name.encode())))  # same grain on every run


if __name__ == "__main__":
    main()
