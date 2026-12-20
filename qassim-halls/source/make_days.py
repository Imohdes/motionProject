"""Day screens (ورش العمل, one per day) in the layout of the original Qassim day screens:
workshops grouped by track, columns عنوان الورشة / الوقت / القاعة, the date pill under
the title ("ورش عمل اليوم الأول" ...), plus the theater workshops of that day as the last
section ("ورش عمل مسرح لقاءات"), as on the Tabuk day screen.

The data comes from halls.py, so the hall edits (new workshops, new times) are included.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import render_page, shoot
from halls import (HALLS, DAYS, DATES, THEATER, THEATER_HALL, T_THEATER,
                   T_SEEK, T_EMP, T_ENT, T_STAFF, T_STU, S1, S2, S3, S4, S5)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "qassim-days")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(HERE, "html"), exist_ok=True)

# SST Arabic, sizes measured from the original day screens
P = dict(FONTS="../fonts", BG="../assets/bg_day.png", SIGN="../assets/sign_icon_hd.png",
         TITLE_SIZE=49.2, TITLE_WEIGHT=700, TITLE_SHIFT=-11.5,
         HEAD_SIZE=36.4, HEAD_WEIGHT=500, HEAD_SHIFT=-4,
         HDR_SIZE=24.4, HDR_WEIGHT=700, HDR_SHIFT=-5,
         ROW_SIZE=17.5, ROW_WEIGHT=500, ROW_SHIFT=-1,
         GREEN_RGB="0,171,100", NAVY_RGB="0,86,140", ORANGE_RGB="222,125,45",
         PILL_TRACK_W=0, PILL_TRACK_H=0, PILL_TRACK_SIZE=0,
         PILL_H=0, PILL_PAD=0, PILL_R=0, PILL_SIZE=0, PILL_GAP=0, PILL_SHIFT=0,
         ROW_DY=-1, HDR_DY=0, SIGN_DY=4)
DATE_PILL_SIZE = 29.3

# Original geometry (x): title column 530-987, time 320-494, hall 137-280, green bar 977-987.
COLS = [
    dict(x=(530, 987), hdr="title", label="عنوان الورشة", label_cx=753, sign_col_index=0, pad=24, sign_inset=32),
    dict(x=(320, 494), hdr="navy", label="الوقت"),
    dict(x=(137, 280), hdr="orange", label="القاعة"),
]

# Vertical layout, arranged like the Tabuk day screen ("ورش عمل اليوم الأول", date under it,
# theater section "ورش عمل مسرح لقاءات" last).  The title block sits under the logo with room
# around it, and the table ends well above the footer logos.  A day has 6 sections and 15-16
# rows (the originals: 5 and 12-13), so rows are 34 px apart instead of 38, header bars are
# 46 px instead of 60, and the gaps between sections shrink to fit.  The sign-language
# legend sits on the footer line next to the logos (bg_day.png).
TITLE_BOX = (0, 174, 1114, 244)
PILL = (332, 265, 783, 315)
FIRST_BAR = 350
BOTTOM = 1770                      # clear space above the footer (legend and logos start at 1842)
BAR_H, HDR_GAP, HDR_H, ROWS_GAP = 44, 52, 46, 10
PAD_TOP, PAD_BOT, PITCH = 19, 23, 34
MAX_GAP = 52

TRACKS = [T_SEEK, T_EMP, T_ENT, T_STAFF, T_STU]
ORDER = {S1: 1, S2: 2, S3: 3, S4: 4, S5: 5}


def day_sections(d):
    """[(heading, [(title, time, hall, sign), ...]), ...] for day index d."""
    out = []
    for tr in TRACKS:
        rows = [(t, tm, str(h), sign) for h, days in HALLS.items() for (t, track, tm, sign) in days[d] if track == tr]
        rows.sort(key=lambda r: (int(r[2]), ORDER[r[1]]))   # by hall, then time (as on the originals)
        if rows:
            out.append((tr, rows))
    out.append((T_THEATER, [(t, tm, THEATER_HALL, False) for t, tm in THEATER[d]]))
    return out


def sec_height(n):
    return HDR_GAP + HDR_H + ROWS_GAP + PAD_TOP + (n - 1) * PITCH + PAD_BOT


def layout(groups):
    content = sum(sec_height(len(r)) for _, r in groups)
    gap = min(MAX_GAP, (BOTTOM - FIRST_BAR - content) / (len(groups) - 1))
    secs, bar = [], FIRST_BAR
    for heading, rows in groups:
        bar_i = round(bar)
        hdr = bar_i + HDR_GAP
        rt = hdr + HDR_H + ROWS_GAP
        secs.append(dict(bar_x=977, bar_top=bar_i, bar_h=BAR_H, head_right=961, head_dy=0, heading=heading,
                         hdr_top=hdr, hdr_h=HDR_H, rows_top=rt, pad_top=PAD_TOP, pad_bot=PAD_BOT, pitch=PITCH,
                         cols=COLS, rows=[dict(cells=[r[0], r[1], r[2]], sign=r[3]) for r in rows]))
        bar += sec_height(len(rows)) + gap
    return secs, gap, rt + PAD_TOP + (len(rows) - 1) * PITCH + PAD_BOT


def date_pill(text):
    x0, y0, x1, y1 = PILL
    return (f'<div class="t" style="left:{x0}px;top:{y0}px;width:{x1-x0}px;height:{y1-y0}px;border-radius:8px;'
            f'background:rgb(221,123,44);font-weight:700;font-size:{DATE_PILL_SIZE}px">'
            f'<span style="transform:translateY(-1.5px)">{text}</span></div>')


# backgrounds: legend moved down + social row restored, and its 4K version
BG = os.path.join(HERE, "assets", "bg_day.png")
BG_4K = os.path.join(HERE, "assets", "bg_day_4k.png")
SRC_BG = os.path.join(HERE, "assets", "bg_clean.png")
if not os.path.exists(BG) or os.path.getmtime(BG) < os.path.getmtime(SRC_BG):
    subprocess.run([sys.executable, os.path.join(HERE, "make_bg_day.py"), BG], check=True)
if not os.path.exists(BG_4K) or os.path.getmtime(BG_4K) < os.path.getmtime(BG):
    subprocess.run([sys.executable, os.path.join(HERE, "upscale_bg.py"), BG, BG_4K, "2160", "3840",
                    "120,1820,310,1912", "28,1906,288,1964"], check=True)
P4K = dict(P, BG="../assets/bg_day_4k.png")
SCALE_4K = 1.92

for d, date in enumerate(DATES):
    day = date.split()[0]
    secs, gap, bottom = layout(day_sections(d))
    for params, suffix, scale in ((P, "", 1), (P4K, "-4k", SCALE_4K)):
        html = os.path.join(HERE, "html", f"day-{day}{suffix}.html")
        render_page(secs, f"ورش عمل {DAYS[d]}", params, TITLE_BOX, html, extras=[date_pill(date)])
        shoot(html, os.path.join(OUT, f"day-{day}{suffix}.png"), scale)
    print("day", day, "sections", len(secs), "gap", round(gap, 1), "rows bottom", bottom)
