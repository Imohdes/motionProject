"""Split the stage-screen design (assets/stage/stage.ai) into animatable layers.

The Illustrator file is a PDF underneath, drawn at the screen's own size
(6656 x 2304). Its background is a single gradient drawing, so instead of
guessing the background behind the shapes (as extract_layers.py must for the
flat JPEGs), it is rendered on its own:

  plate    the background alone (the soft aurora light)
  sprites  one signed layer per neon shape (its lines, fills and glow):
           the full design minus the background, shared out between shapes

The text and photo layers in the file are not used (the text sits under the
background and the photo layer is switched off, as in the design itself).

Output: build/layers_c.npz in the format the renderers read. Shapes are kept
at the working resolution of the renderer (sharper than the JPEG designs);
`s<i>_res` says how many of their pixels make one canvas unit.

Run:  python3 src/extract_stage.py
"""
import os
import re

import cv2
import numpy as np
import pymupdf
from scipy import ndimage

from extract_layers import fit_beam
from render import BUILD, ROOT

SRC = os.path.join(ROOT, "assets", "stage", "stage.ai")
CANVAS_H = 858                  # canvas units, as for the other designs
WORK_H = 1152                   # renderer working height (output / 2)
RES = WORK_H / CANVAS_H         # sprite pixels per canvas unit
LINE_THRESHOLD = 0.3            # how strong a pixel of the neon lines is
EDGE_PTS = 5.402                # the background starts here, not at x = 0


def content_blocks(lines):
    """Top-level q ... Q blocks of a content stream, as (first, last) line indices."""
    depth, start, blocks = 0, None, []
    for i, line in enumerate(lines):
        s = line.strip()
        opens = len(re.findall(r"(^|\s)q(\s|$)", s))
        closes = len(re.findall(r"(^|\s)Q(\s|$)", s))
        if depth == 0 and opens and start is None:
            start = i
        depth += opens - closes
        if depth == 0 and start is not None:
            blocks.append((start, i))
            start = None
    return blocks


def render(stream=None, scale=1.0):
    """Render the page (optionally with a replacement content stream) to float RGB."""
    doc = pymupdf.open(SRC)
    page = doc[0]
    if stream is not None:
        doc.update_stream(page.get_contents()[0], stream.encode("latin1"))
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)
    return cv2.cvtColor(img, cv2.COLOR_RGB2BGR).astype(np.float32) / 255.0


def main():
    doc = pymupdf.open(SRC)
    xref = doc[0].get_contents()[0]
    text = doc.xref_stream(xref).decode("latin1")
    lines = text.split("\n")
    head = lines[:3]                       # layer markers up to the artwork layer
    bg = next(b for b in content_blocks(lines[3:]) if "/Sh0 sh" in "\n".join(lines[3 + b[0]:3 + b[1] + 1]))
    bg_stream = "\n".join(head + lines[3 + bg[0]:3 + bg[1] + 1] + ["EMC", ""])

    # render at full size and average down: clean anti-aliasing for thin lines
    full = cv2.resize(render(), (0, 0), fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    back = cv2.resize(render(bg_stream), (0, 0), fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    # the artboard's first few points (and its last sliver) are not covered by
    # the background: carry the neighbouring column out to the edge
    edge = int(np.ceil(EDGE_PTS * 0.5)) + 1
    for img in (back, full):
        img[:, :edge] = img[:, edge:edge + 1]
        img[:, -2:] = img[:, -3:-2]
    h, w = back.shape[:2]

    diff = full - back
    mag = np.abs(diff).max(2)
    lines_mask = cv2.dilate((mag > LINE_THRESHOLD).astype(np.uint8),
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    labels, n = ndimage.label(lines_mask)
    keep = [i for i in range(1, n + 1) if (labels == i).sum() > 200]   # drop specks
    remap = np.zeros(n + 1, np.int32)
    remap[keep] = np.arange(1, len(keep) + 1)
    labels, n = remap[labels], len(keep)

    # share the difference out: the line detail strictly to the nearest shape,
    # the soft glow smoothly between neighbours (no seams when they move)
    soft = cv2.GaussianBlur(diff, (0, 0), 8 * RES, borderType=cv2.BORDER_REFLECT)
    fine = diff - soft
    dists = np.stack([ndimage.distance_transform_edt(labels != i) for i in range(1, n + 1)])
    rel = dists - dists.min(0)
    w_fine = np.exp(-rel / (2.0 * RES))
    w_fine /= w_fine.sum(0)
    w_soft = np.exp(-rel / (25.0 * RES))
    w_soft /= w_soft.sum(0)

    out = {}
    recon = back.copy()
    for i in range(n):
        layer = fine * w_fine[i][..., None] + soft * w_soft[i][..., None]
        energy = np.abs(layer).max(2)
        ys, xs = np.where(energy > 1.0 / 1024)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        recon[y0:y1, x0:x1] += layer[y0:y1, x0:x1]
        cys, cxs = np.where(labels == i + 1)
        out.update({
            f"s{i}_data": layer[y0:y1, x0:x1].astype(np.float16),
            f"s{i}_origin": np.array([x0, y0], np.float32) / RES,
            f"s{i}_center": np.array([cxs.mean(), cys.mean()], np.float32) / RES,
            f"s{i}_core_box": np.array([cxs.min(), cys.min(), cxs.max(), cys.max()], np.float32) / RES,
            f"s{i}_size": np.float32((max(np.ptp(cxs), np.ptp(cys)) + 1) / RES),
            f"s{i}_res": np.float32(RES),
        })
    err = np.abs(recon - full).max()

    # the gradient was drawn in 8 bits: smooth away its one-step bands
    # (differences of a step or so) but keep any real texture in the light
    smooth = cv2.GaussianBlur(back, (0, 0), 10, borderType=cv2.BORDER_REFLECT)
    keep = np.clip((np.abs(back - smooth).max(2) - 1.5 / 255) / (1.5 / 255), 0, 1)[..., None]
    debanded = smooth * (1 - keep) + back * keep
    cw = int(round(CANVAS_H * w / h))
    plate = cv2.resize(debanded, (cw, CANVAS_H), interpolation=cv2.INTER_AREA)
    core_pt, beam_dir = fit_beam(plate)
    os.makedirs(BUILD, exist_ok=True)
    np.savez_compressed(os.path.join(BUILD, "layers_c.npz"), plate=plate, beam_core=core_pt,
                        beam_dir=beam_dir, sign=np.float32(1.0), n_sprites=n, **out)

    cv2.imwrite(os.path.join(BUILD, "debug_plate_c.jpg"), np.clip(back * 255, 0, 255).astype(np.uint8))
    vis = np.clip(full * 255, 0, 255).astype(np.uint8)
    for i in range(n):
        cx, cy = (out[f"s{i}_center"] * RES).astype(int)
        cv2.circle(vis, (cx, cy), 8, (0, 0, 255), -1)
        cv2.putText(vis, str(i), (cx + 10, cy), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    p0 = (core_pt * RES).astype(int)
    p1 = ((core_pt + beam_dir * 900) * RES).astype(int)
    cv2.line(vis, tuple(p0), tuple(p1), (255, 255, 255), 3)
    cv2.imwrite(os.path.join(BUILD, "debug_shapes_c.jpg"), vis)
    print(f"c: {n} shapes, beam core {core_pt.round(1)}, dir {beam_dir.round(3)}, "
          f"reconstruction error {err:.5f}")


if __name__ == "__main__":
    main()
