"""Split each background design into a clean light plate and one sprite per neon shape.

For every image in assets/bg_*.jpg this writes build/layers_<name>.npz holding:
  plate      the background with the neon shapes painted out (float32, 0..1)
  sprites    one signed difference layer per shape (image - plate), so that
             plate + sum(sprites) reproduces the original image exactly
  beam       the fitted light-beam line (core point and direction)

Run:  python3 src/extract_layers.py
"""
import glob
import os

import cv2
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")

STRONG_THRESHOLD = 0.12    # fine-detail energy that marks a neon line / shape body
CORE_THRESHOLD = 0.06      # looser pass, for the faint shapes
MIN_BEAM_DISTANCE = 50     # shapes live in the corners, away from the light beam
HAZE_RADIUS = 50           # the haze the shapes cast reaches this far, in px
FEATHER = 30               # softness of the shape/plate boundary


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def fit_beam(img):
    """Fit the bright diagonal light beam as a straight line."""
    lum = cv2.GaussianBlur(img.mean(2), (0, 0), 20)
    h, w = lum.shape
    xs = np.arange(int(w * 0.15), int(w * 0.85), 25)
    ys = np.array([np.argmax(lum[:, x]) for x in xs], np.float32)
    slope, intercept = np.polyfit(xs, ys, 1)
    cy, cx = np.unravel_index(np.argmax(lum), lum.shape)
    d = np.array([1.0, slope], np.float32)
    d /= np.linalg.norm(d)
    # core point: the brightest spot, projected onto the line
    core = np.array([cx, slope * cx + intercept], np.float32)
    return core, d


def push_pull_fill(img, valid):
    """Smoothly fill pixels where valid == 0 from the surrounding known pixels."""
    levels = []
    a, wgt = img * valid[..., None], valid.copy()
    while min(a.shape[:2]) > 8:
        levels.append((a, wgt))
        a, wgt = cv2.pyrDown(a), cv2.pyrDown(wgt)
    fill = a / np.maximum(wgt, 1e-6)[..., None]
    for a, wgt in reversed(levels):
        up = cv2.pyrUp(fill, dstsize=(a.shape[1], a.shape[0]))
        est = a / np.maximum(wgt, 1e-6)[..., None]
        k = np.clip(wgt * 4.0, 0, 1)[..., None]
        fill = est * k + up * (1 - k)
    return fill


def extract(path):
    name = os.path.splitext(os.path.basename(path))[0].replace("bg_", "")
    img = cv2.imread(path).astype(np.float32) / 255.0  # BGR
    # the outermost pixel rows/columns of the source are darker (encoder edge);
    # copy their neighbours so they don't show once the image moves
    img[:, 0], img[:, -1] = img[:, 1], img[:, -2]
    img[0], img[-1] = img[1], img[-2]
    h, w = img.shape[:2]
    core_pt, beam_dir = fit_beam(img)
    normal = np.array([-beam_dir[1], beam_dir[0]], np.float32)

    # 1. find shape bodies: strong local detail far from the beam
    hp = np.abs(img - cv2.GaussianBlur(img, (0, 0), 4, borderType=cv2.BORDER_REFLECT)).sum(2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    beam_dist = np.abs((xx - core_pt[0]) * normal[0] + (yy - core_pt[1]) * normal[1])
    away = beam_dist > MIN_BEAM_DISTANCE
    # bright shapes are separated with a strict threshold (their glows would
    # bridge neighbours otherwise); faint shapes that the strict pass misses
    # are picked up by a looser one. A small dilation groups the fragments of
    # one shape (glassy triangles break into pieces).
    strong = cv2.dilate(((hp > STRONG_THRESHOLD) & away).astype(np.uint8), disk(3))
    weak = ((hp > CORE_THRESHOLD) & away).astype(np.uint8)
    far = ndimage.distance_transform_edt(strong == 0) > 10
    faint = cv2.dilate((weak & far).astype(np.uint8), disk(3))
    core = (strong | faint).astype(np.uint8)
    labels, n = ndimage.label(core)
    boxes = ndimage.find_objects(labels)
    keep = [i + 1 for i, b in enumerate(boxes)
            if (b[0].stop - b[0].start) >= 14 and (b[1].stop - b[1].start) >= 14]
    core = np.isin(labels, keep).astype(np.uint8)
    labels, n = ndimage.label(core)

    # 2. clean plate: paint the shapes and their glow out
    # (the whole cluster area is repainted smoothly, so no shape outline is left
    # behind in the plate; the haze around the shapes travels with the sprites)
    big = cv2.dilate(core, disk(HAZE_RADIUS))
    big = ndimage.binary_fill_holes(big).astype(np.float32)
    feather = np.maximum(cv2.GaussianBlur(big, (0, 0), FEATHER / 2), big)
    feather = cv2.GaussianBlur(feather, (0, 0), FEATHER / 2)
    # the background is estimated from everything that is not a shape, the
    # gaps between shapes included; pixels close to a shape count less, as
    # they carry its glow
    dist = ndimage.distance_transform_edt(core == 0)
    valid = np.clip((dist - 25) / 40.0, 0, 1).astype(np.float32)
    # smooth weighted average (keeps no trace of the shapes' outlines);
    # large holes fall back to push-pull
    bv = cv2.GaussianBlur(valid, (0, 0), 40, borderType=cv2.BORDER_REFLECT)
    nc = cv2.GaussianBlur(img * valid[..., None], (0, 0), 40, borderType=cv2.BORDER_REFLECT)
    nc /= np.maximum(bv, 1e-4)[..., None]
    pp = cv2.GaussianBlur(push_pull_fill(img, valid), (0, 0), 40, borderType=cv2.BORDER_REFLECT)
    trust = np.clip(bv / 0.15, 0, 1)[..., None]
    fill = nc * trust + pp * (1 - trust)
    plate = img * (1 - feather[..., None]) + fill * feather[..., None]

    # 3. one signed sprite per shape. The fine detail (the neon line itself)
    #    goes strictly to the nearest shape, so no shape leaves a copy of its
    #    outline on a neighbour; the soft glow and shading are shared out
    #    smoothly, so no seam opens between neighbours when they move.
    diff = img - plate
    soft = cv2.GaussianBlur(diff, (0, 0), 8, borderType=cv2.BORDER_REFLECT)
    fine = diff - soft
    dists = np.stack([ndimage.distance_transform_edt(labels != i) for i in range(1, n + 1)])
    rel = dists - dists.min(0)
    w_fine = np.exp(-rel / 2.0)
    w_fine /= w_fine.sum(0)
    w_soft = np.exp(-rel / 25.0)
    w_soft /= w_soft.sum(0)

    sprites = []
    for i in range(n):
        layer = fine * w_fine[i][..., None] + soft * w_soft[i][..., None]
        energy = np.abs(layer).max(2)
        ys, xs = np.where(energy > 1.0 / 1024)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        cys, cxs = np.where(labels == i + 1)
        sprites.append(dict(
            data=layer[y0:y1, x0:x1].astype(np.float16),
            origin=np.array([x0, y0], np.float32),
            center=np.array([cxs.mean(), cys.mean()], np.float32),
            core_box=np.array([cxs.min(), cys.min(), cxs.max(), cys.max()], np.float32),
            size=float(max(np.ptp(cxs), np.ptp(cys)) + 1),
        ))

    recon = plate.copy()
    for s in sprites:
        x0, y0 = s["origin"].astype(int)
        sh, sw = s["data"].shape[:2]
        recon[y0:y0 + sh, x0:x0 + sw] += s["data"].astype(np.float32)
    err = np.abs(recon - img).max()

    os.makedirs(BUILD, exist_ok=True)
    np.savez_compressed(
        os.path.join(BUILD, f"layers_{name}.npz"),
        plate=plate.astype(np.float32),
        beam_core=core_pt, beam_dir=beam_dir,
        n_sprites=n,
        **{f"s{i}_{k}": v for i, s in enumerate(sprites) for k, v in s.items()},
    )
    dbg = np.clip(plate * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(BUILD, f"debug_plate_{name}.jpg"), dbg)
    vis = cv2.cvtColor((core * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    for s in sprites:
        cx, cy = s["center"].astype(int)
        cv2.circle(vis, (cx, cy), 6, (0, 0, 255), -1)
    cv2.imwrite(os.path.join(BUILD, f"debug_shapes_{name}.png"), vis)
    print(f"{name}: {n} shapes, beam core {core_pt.round(1)}, dir {beam_dir.round(3)}, "
          f"reconstruction error {err:.5f}")


if __name__ == "__main__":
    for p in sorted(glob.glob(os.path.join(ROOT, "assets", "bg_*.jpg"))):
        extract(p)
