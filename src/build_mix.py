"""Design 1's neon shapes on the stage-screen background (variant d).

Takes the background of the stage design (build/layers_c.npz) and the shapes
of design 1 (build/layers_a.npz), so render_motion.py can play design 1's
motion over the new background. The clusters are re-composed for the stage:
  top right    fewer shapes, smaller (the cluster shrinks into its corner)
  bottom left  bigger (the cluster grows out of its corner), same shapes
The shapes keep design 1's exact motion: the ones left out of the top-right
cluster stay in the file, hidden, so every shape gets the same motion as in
design 1's video.

Run:  python3 src/build_mix.py && python3 src/render_motion.py --variant d
"""
import os

import cv2
import numpy as np

from extract_layers import fit_beam
from render import BUILD

TOP_KEEP = [2, 3, 4, 5, 6, 10, 11, 13]   # design 1's top-right shapes that stay
TOP_SCALE = 0.8
BOTTOM = list(range(14, 22))             # design 1's bottom-left shapes
BOTTOM_SCALE = 1.45
# extra shapes for the bottom-left corner: (copy of shape, centre x, centre y,
# size, mirrored) in design 1's source coordinates (2000 x 858)
EXTRA = []


def feather(data, ramp=24):
    """Fade a sprite out toward its borders (copies must not show cut glow)."""
    h, w = data.shape[:2]
    wy = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / ramp, 0, 1)
    wx = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / ramp, 0, 1)
    win = np.outer(wy * wy * (3 - 2 * wy), wx * wx * (3 - 2 * wx)).astype(np.float32)
    return data * win[..., None]


def scaled(a, i, corner, k):
    """Shape i of design 1, grown or shrunk by k about a corner of the design."""
    data = a[f"s{i}_data"].astype(np.float32)
    h, w = data.shape[:2]
    data = cv2.resize(data, (max(int(round(w * k)), 1), max(int(round(h * k)), 1)),
                      interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    c = np.asarray(corner, np.float32)
    move = lambda p: c + (p - c) * k
    box = a[f"s{i}_core_box"].astype(np.float32)
    return dict(data=data, origin=move(a[f"s{i}_origin"]), center=move(a[f"s{i}_center"]),
                core_box=np.concatenate([move(box[:2]), move(box[2:])]),
                size=np.float32(a[f"s{i}_size"] * k))


def copy_at(a, i, cx, cy, k, mirror):
    """A free-floating copy of shape i, centred at (cx, cy), k times its size."""
    data = a[f"s{i}_data"].astype(np.float32)
    if mirror:
        data = data[:, ::-1]
    h, w = data.shape[:2]
    data = feather(cv2.resize(data, (int(round(w * k)), int(round(h * k))),
                              interpolation=cv2.INTER_CUBIC))
    o, c = a[f"s{i}_origin"].astype(np.float32), a[f"s{i}_center"].astype(np.float32)
    rel = (c - o) * k
    if mirror:
        rel[0] = data.shape[1] - rel[0]
    box = a[f"s{i}_core_box"].astype(np.float32)
    half = (box[2:] - box[:2]) * k / 2
    centre = np.array([cx, cy], np.float32)
    return dict(data=data, origin=centre - rel, center=centre,
                core_box=np.concatenate([centre - half, centre + half]),
                size=np.float32(a[f"s{i}_size"] * k))


def main():
    a = np.load(os.path.join(BUILD, "layers_a.npz"))
    c = np.load(os.path.join(BUILD, "layers_c.npz"))
    sh, sw = a["plate"].shape[:2]
    # the background at design 1's source size: the renderer then lays it out
    # (and places the shapes) exactly as it does for design 1
    plate = cv2.resize(c["plate"], (sw, sh), interpolation=cv2.INTER_AREA)
    core, beam_dir = fit_beam(plate)

    shapes = [scaled(a, i, (0, sh), BOTTOM_SCALE) if i in BOTTOM else scaled(a, i, (sw, 0), TOP_SCALE)
              for i in range(int(a["n_sprites"]))]
    hidden = [i not in BOTTOM and i not in TOP_KEEP for i in range(len(shapes))]
    shapes += [copy_at(a, *e) for e in EXTRA]
    hidden += [False] * len(EXTRA)

    # keep sprites inside the design (anything past its edges is cut there,
    # as in design 1) and check that no two shapes sit on top of each other
    out = {}
    for n, s in enumerate(shapes):
        data, o = s["data"], s["origin"].copy()
        x0, y0 = int(round(o[0])), int(round(o[1]))
        h, w = data.shape[:2]
        cx0, cy0 = max(-x0, 0), max(-y0, 0)
        cx1, cy1 = min(w, sw - x0), min(h, sh - y0)
        data = data[cy0:cy1, cx0:cx1]
        out.update({f"s{n}_data": data.astype(np.float16),
                    f"s{n}_origin": np.array([x0 + cx0, y0 + cy0], np.float32),
                    f"s{n}_center": s["center"], f"s{n}_core_box": s["core_box"],
                    f"s{n}_size": s["size"], f"s{n}_hidden": np.uint8(hidden[n])})
    centres = np.array([s["center"] for s, hid in zip(shapes, hidden) if not hid])
    sizes = np.array([float(s["size"]) for s, hid in zip(shapes, hidden) if not hid])
    worst = min((np.linalg.norm(centres[i] - centres[j]) - (sizes[i] + sizes[j]) / 2, i, j)
                for i in range(len(centres)) for j in range(i + 1, len(centres)))
    np.savez_compressed(os.path.join(BUILD, "layers_d.npz"), plate=plate, beam_core=core,
                        beam_dir=beam_dir, sign=np.float32(1.0), n_sprites=len(shapes), **out)
    print(f"d: {len(TOP_KEEP)} shapes top right, {len(BOTTOM) + len(EXTRA)} bottom left "
          f"({sum(hidden)} hidden); "
          f"closest pair {worst[1]},{worst[2]} gap {worst[0]:.0f}")


if __name__ == "__main__":
    main()
