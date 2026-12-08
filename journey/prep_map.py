"""Re-style the venue map for the Liqaa identity.

1. Removes the beige floor plate around the venue (the part connected to the outer edge), with a
   soft matte so anti-aliased edges and cast shadows fade out instead of leaving a beige halo.
2. Re-grades the illustration toward the campaign palette so it reads as a new artwork:
   warm sand architecture → light stone with a teal cast, asphalt → deep brand blue,
   while saturated details (people, routes, trees) keep their colour.

usage: python3 journey/prep_map.py <in_map.png> <out.png>
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGBA')).astype(np.float32)
rgb, a0 = im[..., :3], im[..., 3] / 255.0
H, W = a0.shape

GROUND = np.array([241, 237, 226], np.float32)
d = np.sqrt(((rgb - GROUND) ** 2).sum(-1))

# --- 1. floor plate: ground-coloured pixels connected to the outer border
x0 = rgb / 255.0
sat0 = (x0.max(-1) - x0.min(-1)) / np.maximum(x0.max(-1), 1e-6)
lum0 = 0.2126 * x0[..., 0] + 0.7152 * x0[..., 1] + 0.0722 * x0[..., 2]
rows = np.arange(H)[:, None] * np.ones((1, W))
haze = (sat0 < 0.16) & (lum0 > 0.78) & (rows > 0.62 * H) & (a0 < 0.985)   # pale semi-transparent fade at the plate's bottom edge
cand = ((d < 10) | haze) & (a0 > 0.02)
lab, n = ndimage.label(cand)
sizes = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
edge = np.zeros_like(cand)
edge[:4, :] = edge[-4:, :] = edge[:, :4] = edge[:, -4:] = True
# components that touch the border (through the faded transparent margin) or are very large
touch = set(np.unique(lab[ndimage.binary_dilation(edge | (a0 < 0.6), iterations=6) & cand]))
keep_ids = [i + 1 for i in range(n) if (i + 1) in touch or sizes[i] > 0.04 * H * W]
floor = np.isin(lab, keep_ids)
zone = ndimage.binary_dilation(floor, iterations=5)           # include anti-aliased edges
# soft matte inside the zone: distance from the floor colour -> opacity
k = np.clip((d - 7.0) / 38.0, 0, 1)
k = np.where(haze, np.clip((0.86 - lum0) / 0.2, 0, 1) * k, k)
alpha_floor = np.where(floor, 0.0, np.where(zone, k, 1.0))
alpha_floor = ndimage.gaussian_filter(alpha_floor, 0.6)
alpha_floor = np.where(zone, alpha_floor, 1.0)
# un-premultiply the floor colour out of edge pixels
af = np.maximum(alpha_floor[..., None], 1e-3)
rgb2 = np.where(zone[..., None], np.clip((rgb - (1 - alpha_floor[..., None]) * GROUND) / af, 0, 255), rgb)
alpha = a0 * alpha_floor

# --- 2. palette re-grade
x = rgb2 / 255.0
mx, mn = x.max(-1), x.min(-1)
sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
lum = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]


def grad(t, stops):
    t = np.clip(t, 0, 1)
    pos = np.array([s[0] for s in stops]); cols = np.array([s[1] for s in stops], np.float32) / 255
    out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, pos, cols[:, c])
    return out


# luminance → brand-tinted ramp (deep blue shadows, teal mids, warm stone highlights)
ramp = grad(lum, [(0.0, (8, 40, 66)), (0.30, (14, 74, 108)), (0.55, (86, 150, 156)),
                  (0.78, (214, 226, 214)), (0.92, (246, 242, 233)), (1.0, (255, 255, 252))])
hue_warm = (x[..., 0] >= x[..., 2])                          # sand / beige / grey family
w = (1 - np.clip((sat - 0.30) / 0.30, 0, 1))                 # leave saturated details alone
w = w * np.where(hue_warm, 0.80, 0.55)
out = x * (1 - w[..., None]) + ramp * w[..., None]
# nudge remaining greens/oranges/blues toward the exact brand hues
brand = np.array([[1, 170, 107], [220, 123, 44], [0, 86, 136]], np.float32) / 255
for b in brand:
    dist = np.sqrt(((out - b) ** 2).sum(-1))
    m = np.clip(1 - dist / 0.28, 0, 1)[..., None] * 0.5
    out = out * (1 - m) + b * m

res = np.dstack([np.clip(out, 0, 1) * 255, np.clip(alpha, 0, 1) * 255]).round().astype(np.uint8)
Image.fromarray(res, 'RGBA').save(dst, optimize=True)
print('wrote', dst, 'floor px removed:', int(floor.sum()))
