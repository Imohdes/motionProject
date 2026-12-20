"""Background for the day screens: bg_clean.png with the social accounts row put back
and the sign-language legend moved down to the footer line, which leaves room for
the theater workshops.

The legend is white, so it is lifted off with a white-over-background alpha and
composited again lower down.  The social row is copied from the original screen.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assets", "bg_clean.png")
ORIG = os.path.join(HERE, "originals", "day-21.webp")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "assets", "bg_day.png")

LEGEND = (128, 1762, 305, 1842)   # legend area kept in bg_clean.png
LEGEND_DY = 64                    # legend top lines up with the top of the footer logos
SOCIAL = (28, 1906, 288, 1964)    # X / Snapchat / LinkedIn / Instagram + HRDFKSA


def harmonic_fill(img, holes):
    """Fill the hole pixels with the solution of Laplace's equation (smooth backdrop)."""
    out = img.copy()
    lab, _ = ndi.label(holes)
    for k, sl in enumerate(ndi.find_objects(lab), 1):
        y0, y1 = max(sl[0].start - 1, 0), min(sl[0].stop + 1, img.shape[0])
        x0, x1 = max(sl[1].start - 1, 0), min(sl[1].stop + 1, img.shape[1])
        sub = lab[y0:y1, x0:x1] == k
        idx = -np.ones(sub.shape, int)
        pts = np.argwhere(sub)
        n = len(pts)
        idx[sub] = np.arange(n)
        rows, cols, vals = [np.arange(n)], [np.arange(n)], [np.full(n, 4.0)]
        b = np.zeros((n, 3))
        F = img[y0:y1, x0:x1]
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qy, qx = pts[:, 0] + dy, pts[:, 1] + dx
            inb = (qy >= 0) & (qy < sub.shape[0]) & (qx >= 0) & (qx < sub.shape[1])
            qyc, qxc = np.clip(qy, 0, sub.shape[0] - 1), np.clip(qx, 0, sub.shape[1] - 1)
            inner = inb & sub[qyc, qxc]
            rows.append(np.nonzero(inner)[0]); cols.append(idx[qyc[inner], qxc[inner]]); vals.append(np.full(inner.sum(), -1.0))
            bd = inb & ~sub[qyc, qxc]
            b[bd] += F[qyc[bd], qxc[bd]]
        M = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsc()
        out[pts[:, 0] + y0, pts[:, 1] + x0] = np.stack([spsolve(M, b[:, c]) for c in range(3)], 1)
    return out


bg = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float64)
orig = np.asarray(Image.open(ORIG).convert("RGB")).astype(np.float64)
H, W = bg.shape[:2]

# 1. backdrop without the legend
x0, y0, x1, y1 = LEGEND
holes = np.zeros((H, W), bool)
holes[y0:y1, x0:x1] = True
plain = harmonic_fill(bg, holes)

# 2. legend as white over the backdrop: per-channel alpha
a = (bg[y0:y1, x0:x1] - plain[y0:y1, x0:x1]) / np.maximum(255 - plain[y0:y1, x0:x1], 1)
a = np.clip(a, 0, 1)
a[a.max(2) < 0.03] = 0             # no backdrop residue carried along

# 3. legend composited lower down, social row restored from the original
out = plain.copy()
ny0, ny1 = y0 + LEGEND_DY, y1 + LEGEND_DY
under = out[ny0:ny1, x0:x1]
out[ny0:ny1, x0:x1] = under + a * (255 - under)
sx0, sy0, sx1, sy1 = SOCIAL
out[sy0:sy1, sx0:sx1] = orig[sy0:sy1, sx0:sx1]

Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(OUT)
print("saved", OUT, "legend now at y", ny0, "-", ny1)
