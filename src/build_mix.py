"""Design 1's neon shapes on the stage-screen background (variant d).

Takes the background of the stage design (build/layers_c.npz) and every shape
of design 1 (build/layers_a.npz), so render_motion.py can play design 1's
exact motion over the new background.

Run:  python3 src/build_mix.py && python3 src/render_motion.py --variant d
"""
import os

import cv2
import numpy as np

from extract_layers import fit_beam
from render import BUILD


def main():
    a = np.load(os.path.join(BUILD, "layers_a.npz"))
    c = np.load(os.path.join(BUILD, "layers_c.npz"))
    sh, sw = a["plate"].shape[:2]
    # the background at design 1's source size: the renderer then lays it out
    # (and places the shapes) exactly as it does for design 1
    plate = cv2.resize(c["plate"], (sw, sh), interpolation=cv2.INTER_AREA)
    core, beam_dir = fit_beam(plate)
    shapes = {k: a[k] for k in a.files if k.startswith("s") and k[1].isdigit()}
    np.savez_compressed(os.path.join(BUILD, "layers_d.npz"), plate=plate, beam_core=core,
                        beam_dir=beam_dir, sign=np.float32(1.0), n_sprites=a["n_sprites"], **shapes)
    print(f"d: {int(a['n_sprites'])} shapes of design 1 on the stage background, "
          f"beam core {core.round(1)}, dir {beam_dir.round(3)}")


if __name__ == "__main__":
    main()
