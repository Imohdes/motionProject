import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import render_page, shoot, ROW_PITCH
from halls import HALLS, DAYS, DATES

HERE = os.path.dirname(os.path.abspath(__file__))
# --no-track: the same screens without the track (المسار) column, written to ../no-track/
NO_TRACK = "--no-track" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = ARGS[0] if ARGS else os.path.join(HERE, "..", "no-track") if NO_TRACK else os.path.join(HERE, "..")
SUFFIX = "-no-track" if NO_TRACK else ""
os.makedirs(OUT, exist_ok=True)

# paths are relative to the generated html/ folder
P = dict(FONTS="../fonts", BG="../assets/bg_clean.png", SIGN="../assets/sign_icon_hd.png",
         # SST Arabic, sizes measured from the original Qassim / Tabuk screens
         TITLE_SIZE=62, TITLE_WEIGHT=700, TITLE_SHIFT=-11.5,
         HEAD_SIZE=36.4, HEAD_WEIGHT=500, HEAD_SHIFT=-4,
         HDR_SIZE=24.4, HDR_WEIGHT=700, HDR_SHIFT=-5,
         ROW_SIZE=17.5, ROW_WEIGHT=500, ROW_SHIFT=-1,
         GREEN_RGB="0,171,100", NAVY_RGB="0,86,140", ORANGE_RGB="222,125,45",
         PILL_TRACK_W=180, PILL_TRACK_H=30, PILL_TRACK_SIZE=16.5,
         PILL_H=42, PILL_PAD=20, PILL_R=8, PILL_SIZE=23.5, PILL_GAP=18, PILL_SHIFT=4,
         ROW_DY=0, HDR_DY=0)

# Tabuk hall-screen geometry
BAR_TOP0 = 502
BAR_H = 45
HDR_GAP = 62      # bar top -> header top
ROWS_GAP = 16     # header bottom -> rows top
PAD_TOP, PAD_BOT = 34, 35
SEC_GAP = 63      # rows bottom -> next bar top
TITLE_BOX = (0, 260, 1129, 330)

# Same outer width as the Tabuk screen (141-989), but the workshop-title column is
# widened (340 -> 450 px) so titles sit at full size with room around them.
# One identity colour per track (taken from the Qassim / HRDF material):
# green and orange of the لقاءات logo, the navy of the header bars,
# and the blue and mint accents of the event artwork.
from halls import T_SEEK, T_EMP, T_ENT, T_STAFF, T_STU
NAVY_TEXT = "#083A63"
TRACK_COLORS = {
    T_SEEK:  ("#00AB64", "#FFFFFF"),   # green
    T_EMP:   ("#0B4F8A", "#FFFFFF"),   # navy
    T_ENT:   ("#DD7B2C", "#FFFFFF"),   # orange
    T_STAFF: ("#1691D0", "#FFFFFF"),   # blue
    T_STU:   ("#28D3A1", NAVY_TEXT),   # mint
}

COLS = [
    dict(x=(539, 989), hdr="title", label="عنوان الورشة", sign_col_index=0, pad=24),
    dict(x=(326, 526), hdr="navy", label="المسار", pad=4, pills=TRACK_COLORS),
    dict(x=(141, 313), hdr="orange", label="الوقت"),
]
# Without the track column the table keeps the same outer width (141-989): the title
# column takes the freed space and the time column is a little wider.
COLS_NO_TRACK = [
    dict(x=(380, 989), hdr="title", label="عنوان الورشة", sign_col_index=0, pad=24),
    dict(x=(141, 367), hdr="orange", label="الوقت"),
]

import numpy as np
from PIL import Image
BGARR = np.asarray(Image.open(os.path.join(HERE, "assets", "bg_clean.png")).convert("RGB")).astype(int)
BRIGHT = "2,196,108"   # brighter identity green used on the Qassim screens where the backdrop is green


def accent_for(y0, y1, x0=979, x1=989):
    r, g, b = BGARR[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return BRIGHT if (g > 140 and b < 125 and r < 60) else None


# 4K portrait export (2160x3840): text is vector, the background is upscaled once
SCALE_4K = 1.92
BG_4K = os.path.join(HERE, "assets", "bg_clean_4k.png")
if not os.path.exists(BG_4K) or os.path.getmtime(BG_4K) < os.path.getmtime(os.path.join(HERE, "assets", "bg_clean.png")):
    import subprocess
    subprocess.run([sys.executable, os.path.join(HERE, "upscale_bg.py"), os.path.join(HERE, "assets", "bg_clean.png"), BG_4K, "2160", "3840"], check=True)
P4K = dict(P, BG="../assets/bg_clean_4k.png")

for hall, days in HALLS.items():
    secs = []
    bar = BAR_TOP0
    for d, rows in enumerate(days):
        hdr = bar + HDR_GAP
        rt = hdr + 60 + ROWS_GAP
        acc = accent_for(bar, hdr + 60)
        secs.append(dict(accent=acc, bar_x=979, bar_top=bar, bar_h=BAR_H, head_right=964, head_dy=0, heading=DAYS[d], date=DATES[d],
                         hdr_top=hdr, rows_top=rt, pad_top=PAD_TOP, pad_bot=PAD_BOT, cols=COLS_NO_TRACK if NO_TRACK else COLS,
                         rows=[dict(cells=[r[0], r[2]] if NO_TRACK else [r[0], r[1], r[2]], sign=r[3]) for r in rows]))
        rb = rt + PAD_TOP + (len(rows) - 1) * ROW_PITCH + PAD_BOT
        bar = rb + SEC_GAP
    html = os.path.join(HERE, "html", f"hall-{hall}{SUFFIX}.html")
    os.makedirs(os.path.dirname(html), exist_ok=True)
    render_page(secs, f"القاعة ({hall})", P, TITLE_BOX, html)
    shoot(html, os.path.join(OUT, f"hall-{hall}.png"))
    html4k = os.path.join(HERE, "html", f"hall-{hall}{SUFFIX}-4k.html")
    render_page(secs, f"القاعة ({hall})", P4K, TITLE_BOX, html4k)
    shoot(html4k, os.path.join(OUT, f"hall-{hall}-4k.png"), SCALE_4K)
    print("hall", hall, "last rows bottom", rb)
