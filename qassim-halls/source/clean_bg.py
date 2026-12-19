"""Reconstruct the clean Qassim background from the three day screens.

Row boxes are a flat white overlay at alpha ~0.06, so they are un-blended.
Headings, header bars, title, pill and legend are masked; text inside row
boxes is masked.  The three images are fused, remaining holes are filled
with a harmonic (Laplace) fill.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import lil_matrix, csr_matrix
from scipy.sparse.linalg import spsolve

SRC = sys.argv[1]
OUT = sys.argv[2]

A = 0.06
COLS = [(138, 280), (320, 494), (532, 987)]
# (header_top, rows_top, rows_bottom) per section
SECTIONS = {
    1: [(402, 478, 643), (757, 832, 881), (995, 1071, 1170), (1283, 1358, 1483), (1596, 1673, 1758)],
    2: [(402, 478, 713), (823, 898, 982), (1093, 1168, 1285), (1393, 1470, 1510), (1621, 1697, 1742)],
    3: [(402, 477, 647), (748, 823, 907), (1008, 1083, 1184), (1283, 1358, 1482), (1584, 1659, 1746)],
}
COMMON_HOLES = [
    (420, 160, 705, 245),   # title
    (322, 250, 792, 318),   # date pill
]
REGION = (100, 160, 1030, 1842)  # area that gets replaced
H, W = 2000, 1125


def rrect_mask(x0, y0, x1, y1, r):
    m = np.zeros((H, W), bool)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    cx = np.clip(xx, x0 + r, x1 - 1 - r)
    cy = np.clip(yy, y0 + r, y1 - 1 - r)
    m[y0:y1, x0:x1] = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
    return m


def rect_mask(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    return m


FILES = {1: "day-21.webp", 2: "day-23.webp", 3: "day-22.webp"}  # SECTIONS below are keyed by these
ims = {i: np.asarray(Image.open(f"{SRC}/{f}").convert("RGB")).astype(np.float64) for i, f in FILES.items()}

num = np.zeros((H, W, 3))
den = np.zeros((H, W))
for i, im in ims.items():
    w = np.ones((H, W))
    est = im.copy()
    hole = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in COMMON_HOLES:
        hole |= rect_mask(x0, y0, x1, y1)
    for ht, rt, rb in SECTIONS[i]:
        hole |= rect_mask(585, ht - 64, 996, ht - 2)        # track heading + green bar
        hole |= rect_mask(132, ht - 4, 993, ht + 64)         # header bars
        for x0, x1 in COLS:
            box = rrect_mask(x0, rt, x1, rb, 14)
            edge = ndi.binary_dilation(box, iterations=3) & ~ndi.binary_erosion(box, iterations=3)
            inner = box & ~edge
            est[inner] = (im[inner] - A * 255) / (1 - A)
            w[inner] = 0.35
            hole |= edge
            # text / icon strokes inside the box
            L = im.min(2)
            bgL = ndi.grey_opening(L, size=(11, 11))
            txt = (L - bgL > 10) & ndi.binary_dilation(box, iterations=2)
            txt = ndi.binary_dilation(txt, iterations=3)
            hole |= txt
    w[hole] = 0
    num += est * w[..., None]
    den += w

known = den > 0
fused = np.where(known[..., None], num / np.maximum(den, 1e-9)[..., None], 0)

# Only fill inside the region; outside we keep image 1 untouched later
rx0, ry0, rx1, ry1 = REGION
reg = np.zeros((H, W), bool)
reg[ry0:ry1, rx0:rx1] = True
# social-media accounts row at the bottom left (X / Snapchat / LinkedIn / Instagram + HRDFKSA): removed
SOCIAL = (28, 1906, 288, 1964)
known[SOCIAL[1]:SOCIAL[3], SOCIAL[0]:SOCIAL[2]] = False
reg[SOCIAL[1]:SOCIAL[3], SOCIAL[0]:SOCIAL[2]] = True
holes = reg & ~known
print("hole pixels:", holes.sum())

# harmonic fill per connected component (vectorised sparse Laplace solve)
from scipy.sparse import coo_matrix
lab, n = ndi.label(holes)
out = fused.copy()
objs = ndi.find_objects(lab)
for k, sl in enumerate(objs, 1):
    y0 = max(sl[0].start - 1, 0); y1 = min(sl[0].stop + 1, H)
    x0 = max(sl[1].start - 1, 0); x1 = min(sl[1].stop + 1, W)
    sub = (lab[y0:y1, x0:x1] == k)
    idx = -np.ones(sub.shape, int)
    pts = np.argwhere(sub)
    N = len(pts)
    idx[sub] = np.arange(N)
    rows = [np.arange(N)]; cols = [np.arange(N)]; vals = [np.full(N, 4.0)]
    b = np.zeros((N, 3))
    F = fused[y0:y1, x0:x1]
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        qy = pts[:, 0] + dy; qx = pts[:, 1] + dx
        inb = (qy >= 0) & (qy < sub.shape[0]) & (qx >= 0) & (qx < sub.shape[1])
        qyc = np.clip(qy, 0, sub.shape[0] - 1); qxc = np.clip(qx, 0, sub.shape[1] - 1)
        inner = inb & sub[qyc, qxc]
        rows.append(np.nonzero(inner)[0]); cols.append(idx[qyc[inner], qxc[inner]]); vals.append(np.full(inner.sum(), -1.0))
        bd = inb & ~sub[qyc, qxc]
        b[bd] += F[qyc[bd], qxc[bd]]
    M = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N)).tocsc()
    sol = np.stack([spsolve(M, b[:, c]) for c in range(3)], 1)
    out[pts[:, 0] + y0, pts[:, 1] + x0] = sol

final = ims[1].copy()
final[reg] = out[reg]
# keep the original sign-language legend pixels (identical in all three)
final[1762:1842, 128:305] = ims[1][1762:1842, 128:305]
# feather the region border by 0 (region edges sit on clean background anyway)
Image.fromarray(np.clip(final, 0, 255).round().astype(np.uint8)).save(OUT)
Image.fromarray((holes * 255).astype(np.uint8)).save(OUT.replace(".png", "_holes.png"))
print("saved", OUT)
