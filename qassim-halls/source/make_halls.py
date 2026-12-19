import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import render_page, shoot, ROW_PITCH
from halls import HALLS, DAYS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..")
os.makedirs(OUT, exist_ok=True)

# paths are relative to the generated html/ folder
P = dict(FONTS="../fonts", BG="../assets/bg_clean.png", SIGN="../assets/sign_icon.png",
         TITLE_SIZE=63, TITLE_WEIGHT=700, HEAD_SIZE=39, HEAD_WEIGHT=500, HDR_SIZE=25.7, HDR_WEIGHT=700,
         ROW_SIZE=19.5, ROW_WEIGHT=400, GREEN_RGB="0,171,100", NAVY_RGB="0,86,140", ORANGE_RGB="222,125,45",
         ROW_DY=0, HDR_DY=-2)

# Tabuk hall-screen geometry
BAR_TOP0 = 502
BAR_H = 45
HDR_GAP = 62      # bar top -> header top
ROWS_GAP = 16     # header bottom -> rows top
PAD_TOP, PAD_BOT = 34, 35
SEC_GAP = 63      # rows bottom -> next bar top
TITLE_BOX = (0, 260, 1129, 330)

COLS = [
    dict(x=(649, 989), hdr="title", label="عنوان الورشة", sign_col_index=0, label_cx=833),
    dict(x=(335, 636), hdr="navy", label="المسار", label_cx=474, size=18.5),
    dict(x=(141, 322), hdr="orange", label="الوقت", label_cx=230, size=17, weight=500),
]

import numpy as np
from PIL import Image
BGARR = np.asarray(Image.open(os.path.join(HERE, "assets", "bg_clean.png")).convert("RGB")).astype(int)
BRIGHT = "2,196,108"   # brighter identity green used on the Qassim screens where the backdrop is green


def accent_for(y0, y1, x0=979, x1=989):
    r, g, b = BGARR[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return BRIGHT if (g > 140 and b < 125 and r < 60) else None


for hall, days in HALLS.items():
    secs = []
    bar = BAR_TOP0
    for d, rows in enumerate(days):
        hdr = bar + HDR_GAP
        rt = hdr + 60 + ROWS_GAP
        acc = accent_for(bar, hdr + 60)
        secs.append(dict(accent=acc, bar_x=979, bar_top=bar, bar_h=BAR_H, head_right=965, head_dy=0, heading=DAYS[d],
                         hdr_top=hdr, rows_top=rt, pad_top=PAD_TOP, pad_bot=PAD_BOT, cols=COLS,
                         rows=[dict(cells=[r[0], r[1], r[2]], sign=r[3]) for r in rows]))
        rb = rt + PAD_TOP + (len(rows) - 1) * ROW_PITCH + PAD_BOT
        bar = rb + SEC_GAP
    html = os.path.join(HERE, "html", f"hall-{hall}.html")
    os.makedirs(os.path.dirname(html), exist_ok=True)
    render_page(secs, f"القاعة ({hall})", P, TITLE_BOX, html)
    shoot(html, os.path.join(OUT, f"hall-{hall}.png"))
    print("hall", hall, "last rows bottom", rb)
