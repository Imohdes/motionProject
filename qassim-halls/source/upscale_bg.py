"""Upscale the clean background for high-resolution export.

Lanczos resize for the whole backdrop (gradient and motifs are smooth), plus a
gentle unsharp mask on the logo areas only (top lockup, footer, sign-language
legend) so the enlarged logos do not look soft.  All text drawn on top of this
background is rendered as vector at the target resolution.
"""
import sys
from PIL import Image, ImageFilter

SRC, OUT, W2, H2 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
LOGOS = [(835, 40, 1095, 165), (680, 1835, 1095, 1962), (130, 1768, 300, 1838)]
# extra areas to sharpen, as x0,y0,x1,y1 (e.g. the moved legend and the social row on the day screens)
LOGOS += [tuple(int(v) for v in a.split(",")) for a in sys.argv[5:]]

src = Image.open(SRC).convert("RGB")
sx, sy = W2 / src.width, H2 / src.height
big = src.resize((W2, H2), Image.LANCZOS)
sharp = big.filter(ImageFilter.UnsharpMask(radius=2.0, percent=90, threshold=2))

# feathered mask over the logo areas
mask = Image.new("L", (W2, H2), 0)
for x0, y0, x1, y1 in LOGOS:
    box = (round(x0 * sx), round(y0 * sy), round(x1 * sx), round(y1 * sy))
    mask.paste(255, box)
mask = mask.filter(ImageFilter.GaussianBlur(6))
Image.composite(sharp, big, mask).save(OUT)
print("saved", OUT, (W2, H2))
