"""Render a clean ID badge (navy holder, white card, photo, Arabic name) and place it on a still.

make_badge.py <still.png> <name> <cx,cy,w,h,angle> <face x0,y0,x1,y1> <out_still.png> <out_badge_rgba.png>

The holder box (centre, size, angle in degrees, clockwise-positive as cv2.minAreaRect reports
for an upright card) is where the badge goes. The photo is cut from the same still (head and
shoulders, background keyed to light grey). The badge is drawn at 10x and downsampled so the
name stays crisp at its real size. The RGBA badge (at 4x) is also saved for per-frame overlays.
"""
import sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

FD = "/tmp/claude-0/-home-user-motionProject/ff284f81-2330-5d38-88f8-cb870b539525/fonts/sst/"
BOLD = FD + "SST-Arabic-Bold.ttf"

still, name, box, face, out_still, out_badge = sys.argv[1:7]
cx, cy, bw, bh, ang = [float(v) for v in box.split(",")]
fx0, fy0, fx1, fy1 = [int(v) for v in face.split(",")]
img = cv2.imread(still)

S = 10                                   # supersampling for the drawing
OUT4 = 4                                 # scale of the saved overlay badge
Wb, Hb = round(bw * S), round(bh * S)

def photo(w, h):
    """Head-and-shoulders crop from the still, green/teal backdrop keyed to soft grey."""
    fw = fx1 - fx0; fcx = (fx0 + fx1) / 2
    pw = fw * 2.5; ph = pw * h / w
    x0 = int(fcx - pw / 2); y0 = int(fy0 - fw * 0.55)
    c = img[max(0, y0):y0 + int(ph), max(0, x0):x0 + int(pw)].astype(np.float32)
    B, G, R = c[..., 0], c[..., 1], c[..., 2]
    # backdrop is green/teal/yellow: G well above B and not below R (skin has R >> G, shemagh red too)
    bg = np.clip((G - B - 20) / 20, 0, 1) * np.clip((G - R + 30) / 15, 0, 1)
    bg = cv2.GaussianBlur(bg, (0, 0), 1.2)[..., None]
    grey = np.array([222, 220, 218], np.float32)
    c = c * (1 - bg) + grey * bg
    c = cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA)
    return Image.fromarray(np.clip(c[..., ::-1], 0, 255).astype(np.uint8))

# colours of the badge already in the still: holder navy and card white, so the new one sits in the same light
H0, W0 = img.shape[:2]
Rm = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
yy, xx = np.mgrid[0:H0, 0:W0]
u = (xx - cx) * np.cos(np.radians(ang)) + (yy - cy) * np.sin(np.radians(ang))
v = -(xx - cx) * np.sin(np.radians(ang)) + (yy - cy) * np.cos(np.radians(ang))
inside = (np.abs(u) < bw / 2 - 1) & (np.abs(v) < bh / 2 - 1)
pix = img[inside].astype(np.float32)
Bc, Gc, Rc = pix[:, 0], pix[:, 1], pix[:, 2]
navy = pix[((Bc - Rc) > 35) & ((Bc - Gc) > 15)]
white = pix[(pix.min(1) > 170) & ((pix.max(1) - pix.min(1)) < 30)]
NAVY = np.median(navy, 0)[::-1] if len(navy) > 20 else np.array([34, 54, 110.])
WHITE = np.percentile(white, 75, axis=0)[::-1] if len(white) > 20 else np.array([240, 241, 244.])
print("sampled navy", NAVY.round(), "white", WHITE.round())
rgb = Image.new("RGB", (Wb, Hb), (0, 0, 0)); al = Image.new("L", (Wb, Hb), 0)
d = ImageDraw.Draw(rgb); da = ImageDraw.Draw(al)
r = round(Wb * 0.10)
da.rounded_rectangle([0, 0, Wb - 1, Hb - 1], r, fill=255)
# navy holder with a soft vertical gradient
top, bot = NAVY * 1.12, NAVY * 0.86
for y in range(Hb):
    t = y / (Hb - 1); col = tuple(int(v) for v in top * (1 - t) + bot * t)
    d.line([(0, y), (Wb, y)], fill=col)
# white card insert
mx, mt, mb = round(Wb * 0.085), round(Hb * 0.105), round(Hb * 0.07)
ix0, iy0, ix1, iy1 = mx, mt, Wb - mx, Hb - mb
d.rounded_rectangle([ix0, iy0, ix1, iy1], round(Wb * 0.045), fill=tuple(int(c) for c in WHITE))
iw, ih = ix1 - ix0, iy1 - iy0
# photo
pw = round(iw * 0.80); ph = round(ih * 0.50)
px0 = ix0 + (iw - pw) // 2; py0 = iy0 + round(ih * 0.07)
rgb.paste(photo(pw, ph), (px0, py0))
# name: as large as fits
ny0 = py0 + ph + round(ih * 0.045); nh = round(ih * 0.23); nw = round(iw * 0.84)
size = 400
while True:
    f = ImageFont.truetype(BOLD, size)
    l, t_, rr, b = d.textbbox((0, 0), name, font=f, direction="rtl", language="ar")
    if rr - l <= nw and b - t_ <= nh: break
    size -= 4
ncx = ix0 + iw / 2; ncy = ny0 + nh / 2
d.text((ncx, ncy), name, font=f, fill=(18, 72, 150), anchor="mm", direction="rtl", language="ar")
# thin orange accent line under the name
tb = d.textbbox((ncx, ncy), name, font=f, anchor="mm", direction="rtl", language="ar")
ly = max(ny0 + nh, tb[3]) + round(ih * 0.03); lw = round(iw * 0.46); lh = max(2, round(ih * 0.022))
d.rounded_rectangle([ix0 + (iw - lw) // 2, ly, ix0 + (iw + lw) // 2, ly + lh], lh // 2, fill=(236, 142, 38))
# faint highlight along the top edge of the holder
hl = Image.new("L", (Wb, Hb), 0); ImageDraw.Draw(hl).rounded_rectangle([2, 2, Wb - 3, Hb - 3], r, outline=255, width=max(2, S // 3))
rgbn = np.array(rgb).astype(np.float32)
hln = (np.array(hl).astype(np.float32) / 255 * np.clip(1 - np.arange(Hb) / (Hb * 0.5), 0, 1)[:, None])[..., None]
rgbn = rgbn + hln * 22
# soft light falloff across the card (top-left brighter), like the body lighting
gy, gx = np.mgrid[0:Hb, 0:Wb]
rgbn = rgbn * (1.03 - 0.06 * gx / Wb - 0.07 * gy / Hb)[..., None]
badge = np.dstack([np.clip(rgbn, 0, 255), np.array(al).astype(np.float32)]).astype(np.uint8)
B = Image.fromarray(badge, "RGBA")
B4 = B.resize((round(bw * OUT4), round(bh * OUT4)), Image.LANCZOS)
b4 = np.array(B4).astype(np.float32)
b4[..., :3] = cv2.GaussianBlur(b4[..., :3], (0, 0), 0.5 * OUT4)       # match the photo's softness (~0.5 px)
B4 = Image.fromarray(np.clip(b4, 0, 255).astype(np.uint8), "RGBA")
B4.save(out_badge)

# place on the still: rotate about the centre, with a small contact shadow
big = np.array(B4).astype(np.float32)
pad = 16 * OUT4
big = cv2.copyMakeBorder(big, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
H4, W4 = big.shape[:2]
M = cv2.getRotationMatrix2D((W4 / 2, H4 / 2), -ang, 1.0 / OUT4)
M[0, 2] += cx - W4 / 2; M[1, 2] += cy - H4 / 2
H, W = img.shape[:2]
lay = cv2.warpAffine(big, M, (W, H), flags=cv2.INTER_LINEAR)
a = lay[..., 3:4] / 255
out = img.astype(np.float32)
sh = cv2.GaussianBlur(np.roll(np.roll(lay[..., 3], 3, 0), 2, 1) / 255, (0, 0), 2.5)[..., None]
out = out * (1 - 0.35 * sh)
rgbL = lay[..., 2::-1][..., :3]
out = rgbL * a + out * (1 - a)
out = out + np.random.default_rng(3).normal(0, 1.4, out.shape) * a                # film grain like the photo
cv2.imwrite(out_still, np.clip(out, 0, 255).astype(np.uint8))
print("font size", size, "badge px", round(bw), round(bh))
