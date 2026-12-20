"""Replace the second line of the live-stream poster ("لقاءات تبوك 2026" -> "لقاءات القصيم 2026")."""
import os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "..", "qassim-halls", "source", "fonts")
SRC = os.path.join(HERE, "original.webp")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "live-qassim.png")
SCALE = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
NEW_TEXT = "لقاءات القصيم 2026"
LINE1 = (291, 1308)          # x extent of line 1: the new line is fitted to the same width
REGION = (262, 892, 1340, 1046)


def harmonic_fill(img, hole):
    out = img.copy(); lab, _ = ndi.label(hole); H, W = hole.shape
    for k, sl in enumerate(ndi.find_objects(lab), 1):
        y0 = max(sl[0].start - 1, 0); y1 = min(sl[0].stop + 1, H); x0 = max(sl[1].start - 1, 0); x1 = min(sl[1].stop + 1, W)
        sub = lab[y0:y1, x0:x1] == k; pts = np.argwhere(sub); N = len(pts)
        idx = -np.ones(sub.shape, int); idx[sub] = np.arange(N)
        rows = [np.arange(N)]; cols = [np.arange(N)]; vals = [np.full(N, 4.0)]; b = np.zeros((N, 3)); F = img[y0:y1, x0:x1]
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qy = pts[:, 0] + dy; qx = pts[:, 1] + dx
            inb = (qy >= 0) & (qy < sub.shape[0]) & (qx >= 0) & (qx < sub.shape[1])
            qyc = np.clip(qy, 0, sub.shape[0] - 1); qxc = np.clip(qx, 0, sub.shape[1] - 1); inner = inb & sub[qyc, qxc]
            rows.append(np.nonzero(inner)[0]); cols.append(idx[qyc[inner], qxc[inner]]); vals.append(np.full(inner.sum(), -1.0))
            bd = inb & ~sub[qyc, qxc]; b[bd] += F[qyc[bd], qxc[bd]]
        M = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N)).tocsc()
        out[pts[:, 0] + y0, pts[:, 1] + x0] = np.stack([spsolve(M, b[:, c]) for c in range(3)], 1)
    return out


img = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float64)
x0, y0, x1, y1 = REGION
crop = img[y0:y1, x0:x1]
L = crop.min(2)
bgL = ndi.grey_opening(L, size=(45, 45))
text = (L - bgL) > 30
text = ndi.binary_dilation(text, iterations=4)
clean = img.copy()
clean[y0:y1, x0:x1] = harmonic_fill(crop, text)

# old line metrics: baseline = bottom of the digits "2026" (left part of the line)
I = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
dig = I[890:1050, 290:575].min(2) > 200
base_old = 890 + np.nonzero(dig.any(1))[0].max()

# render the new line (white on transparent) large, measure, then scale to fit LINE1 width
html = f"""<!DOCTYPE html><html dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:SST;src:url('{FONTS}/SSTArabic-Bold.ttf');font-weight:700}}
html,body{{margin:0;background:transparent}}
span{{position:absolute;right:60px;top:60px;white-space:nowrap;line-height:1;font:700 400px SST;color:#fff}}
</style></head><body><span>{NEW_TEXT}</span><script>document.fonts.ready.then(()=>document.body.dataset.ready=1)</script></body></html>"""
hp = os.path.join(HERE, "newline.html"); open(hp, "w").write(html)
env = {**os.environ, "NODE_PATH": subprocess.check_output(["npm", "root", "-g"]).decode().strip()}
big = os.path.join(HERE, "newline_big.png")
subprocess.run(["node", "-e", f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const p=await b.newPage({{viewport:{{width:4200,height:700}}}});await p.goto('file://{hp}');await p.waitForSelector('body[data-ready]',{{state:'attached'}});
await p.screenshot({{path:'{big}',omitBackground:true}});await b.close()}})()"""], check=True, env=env)
T = Image.open(big).convert("RGBA")
a = np.asarray(T)[..., 3]
ys, xs = np.nonzero(a > 8)
T = T.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
a = np.asarray(T)[..., 3]
# digits are at the left end of the line: their bottom is the baseline
dcols = slice(0, int(T.width * 0.27))
base_new = np.nonzero((a[:, dcols] > 128).any(1))[0].max()

target_w = LINE1[1] - LINE1[0] + 1
k = target_w / T.width
Tw, Th = round(T.width * k), round(T.height * k)
Ts = T.resize((Tw, Th), Image.LANCZOS)
left = LINE1[1] + 1 - Tw
top = round(base_old - base_new * k)
print(f"new line: size≈{400*k:.1f}px  box x {left}-{left+Tw-1}  y {top}-{top+Th-1}  baseline {base_old}")

out = Image.fromarray(clean.round().clip(0, 255).astype(np.uint8)).convert("RGBA")
out.alpha_composite(Ts, (left, top))
out = out.convert("RGB")
if SCALE != 1:
    out = out.resize((round(out.width * SCALE), round(out.height * SCALE)), Image.LANCZOS)
out.save(OUT)
for f in ("newline.html", "newline_big.png"):
    os.remove(os.path.join(HERE, f))
print("saved", OUT, out.size)
