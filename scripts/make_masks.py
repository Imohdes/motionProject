"""Make the person masks in source/masks.

BiRefNet works at 1024x1024, so the photo is cropped to the people area first
(the people sit in the lower half), which doubles the vertical detail. The mask
edge is then refined with closed-form matting on the full-resolution photo.

Usage (one photo per process keeps memory low):
  python scripts/make_masks.py 01
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source", "people")
MASKS = os.path.join(ROOT, "source", "masks")
TOP = 820  # everything above this row is empty space in all four photos


def segment(img_rgb):
    from rembg import new_session, remove
    crop = Image.fromarray(img_rgb[TOP:])
    m = remove(crop, session=new_session("birefnet-portrait"), only_mask=True)
    full = np.zeros(img_rgb.shape[:2], np.uint8)
    full[TOP:] = np.asarray(m)
    return full


def refine(img_rgb, mask):
    from pymatting import estimate_alpha_cf
    m = mask.astype(np.float32) / 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    fg = cv2.erode((m > 0.9).astype(np.uint8), k, iterations=1)
    bg = cv2.erode((m < 0.1).astype(np.uint8), k, iterations=1)
    trimap = np.full(m.shape, 0.5, np.float64)
    trimap[fg > 0] = 1
    trimap[bg > 0] = 0
    # Matting only inside the people area keeps it fast.
    y0 = TOP
    alpha = estimate_alpha_cf(img_rgb[y0:].astype(np.float64) / 255, trimap[y0:])
    out = np.zeros_like(m)
    out[y0:] = np.clip(alpha, 0, 1)
    # Keep BiRefNet's decision where matting disagrees strongly (dark-on-dark areas).
    agree = np.abs(out - m) < 0.6
    out = np.where(agree, out, m)
    return (out * 255 + 0.5).astype(np.uint8)


def main():
    os.makedirs(MASKS, exist_ok=True)
    for f in sorted(os.listdir(SRC)):
        name = os.path.splitext(f)[0]
        if len(sys.argv) > 1 and not any(name.startswith(a) for a in sys.argv[1:]):
            continue
        img = np.asarray(Image.open(os.path.join(SRC, f)).convert("RGB"))
        raw = segment(img)
        Image.fromarray(raw).save(os.path.join(MASKS, name + "_raw.png"))
        Image.fromarray(refine(img, raw)).save(os.path.join(MASKS, name + ".png"))
        print("mask", name, flush=True)


if __name__ == "__main__":
    main()
