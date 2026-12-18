"""White line icons for the eight programmes, in the style of make_icons.py.

Rounded 6px white strokes on a 128 grid, a soft 20% white fill on the main shape and a
solid four-point sparkle as the accent. Writes SVG and a 1024px transparent PNG of each to
output/icons/programmes/, and a preview with the programme names on the brand background
(the preview needs the SST fonts in source/fonts/).

    python scripts/make_programme_icons.py
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from make_icons import ICONS as BASE, SOFT, STROKE, sparkle  # noqa: E402

OUT = os.path.join(ROOT, "output", "icons", "programmes")
TMP = os.path.join(ROOT, "build", "icons", "programmes")
FONTS = os.path.join(ROOT, "source", "fonts")
BG = os.path.join(ROOT, "source", "background", "liqaat_bg_1200x2000.jpg")

# A hand from the left, palm up, holding something above it (support).
HAND = ('<rect x="4" y="84" width="16" height="36" rx="4" fill="none" {s}/>'
        '<path d="M20,90 H40 C46,90 51,91 56,93 L70,98 C77,100 77,109 70,111 L52,110" fill="none" {s}/>'
        '<path d="M20,116 H60 C66,116 71,114 76,111 L108,90 C115,85 111,75 103,79 L82,91" fill="none" {s}/>')


def gear(cx, cy, r):
    """A small gear: a ring with eight teeth."""
    teeth = []
    for i in range(8):
        a = math.pi / 4 * i
        x0, y0 = cx + (r + 1) * math.cos(a), cy + (r + 1) * math.sin(a)
        x1, y1 = cx + (r + 6) * math.cos(a), cy + (r + 6) * math.sin(a)
        teeth.append("M%.1f,%.1f L%.1f,%.1f" % (x0, y0, x1, y1))
    return ('<circle cx="%d" cy="%d" r="%d" fill="none" {s}/>' % (cx, cy, r)
            + '<path d="%s" fill="none" {s}/>' % " ".join(teeth))


ICONS = {
    # 1 Empowerment: the rocket of the pavilion icons.
    "empowerment": ("برنامج التمكين", BASE["empowerment"]),
    # 2 On-the-job training: a hard hat with a gear on it.
    "on_the_job_training": ("برنامج التدريب على رأس العمل", (
        '<path d="M22,82 C22,52 40,32 64,32 C88,32 106,52 106,82 Z" {soft} {s}/>'
        '<rect x="8" y="82" width="112" height="14" rx="7" fill="none" {s}/>'
        + gear(64, 60, 8)
        + sparkle(110, 18, 10) + sparkle(123, 37, 5)
    )),
    # 3 E-learning: a laptop playing a lesson.
    "e_learning": ("برنامج التدريب الإلكتروني", (
        '<rect x="20" y="24" width="88" height="62" rx="8" {soft} {s}/>'
        '<path d="M8,98 H120 L113,110 H15 Z" fill="none" {s}/>'
        '<path d="M57,42 L81,55 L57,68 Z" fill="#fff" {s}/>'
        + sparkle(118, 12, 9) + sparkle(8, 14, 5)
    )),
    # 4 Job-search allowance: a magnifier over a briefcase.
    "job_search_allowance": ("برنامج إعانة البحث عن عمل", (
        '<mask id="lens"><rect x="-10" y="-10" width="150" height="150" fill="#fff"/>'
        '<circle cx="90" cy="84" r="29" fill="#000"/></mask>'
        '<g mask="url(#lens)">'
        '<rect x="6" y="40" width="84" height="60" rx="9" {soft} {s}/>'
        '<path d="M34,40 V32 C34,27 37,24 42,24 H54 C59,24 62,27 62,32 V40" fill="none" {s}/>'
        '<path d="M6,66 H90" fill="none" {s}/>'
        '</g>'
        '<circle cx="90" cy="84" r="21" fill="#fff" fill-opacity=".12" {s}/>'
        '<path d="M106,100 L121,115" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/>'
        + sparkle(110, 26, 10) + sparkle(122, 44, 5)
    )),
    # 5 Income support: a hand holding two coins, a plus on the front one.
    "income_support": ("برنامج دعم الدخل", (
        '<mask id="coin"><rect x="-10" y="-10" width="150" height="150" fill="#fff"/>'
        '<circle cx="58" cy="50" r="28" fill="#000"/></mask>'
        '<circle cx="84" cy="34" r="19" fill="none" mask="url(#coin)" {s}/>'
        '<circle cx="58" cy="50" r="22" {soft} {s}/>'
        '<path d="M58,40 V60 M48,50 H68" fill="none" {s}/>'
        + HAND
        + sparkle(119, 22, 8) + sparkle(124, 40, 4)
    )),
    # 6 Training support: a hand holding a graduation cap.
    "training_support": ("برنامج دعم التدريب", (
        '<path d="M42,44 V58 C42,64 53,68 66,68 C79,68 90,64 90,58 V44" fill="none" {s}/>'
        '<polygon points="66,14 110,34 66,54 22,34" {soft} {s}/>'
        '<path d="M100,39 V58" fill="none" {s}/>'
        '<circle cx="100" cy="62" r="4" fill="#fff"/>'
        + HAND
        + sparkle(18, 14, 9) + sparkle(6, 32, 5)
    )),
    # 7 Career guidance: a signpost.
    "career_guidance": ("برنامج التوجيه والإرشاد المهني", (
        '<path d="M56,14 V118 M38,118 H74" fill="none" {s}/>'
        '<path d="M56,24 H100 L114,37 L100,50 H56 Z" {soft} {s}/>'
        '<path d="M56,62 H24 L10,75 L24,88 H56 Z" {soft} {s}/>'
        + sparkle(104, 96, 10) + sparkle(119, 80, 5)
    )),
    # 8 Job accommodation (matching): the job seeker and the employer (with a tie) in two
    #   overlapping circles, a check where they meet.
    "job_accommodation": ("برنامج المواءمة الوظيفية", (
        '<mask id="match"><rect x="-10" y="-10" width="150" height="150" fill="#000"/>'
        '<circle cx="44" cy="68" r="38" fill="#fff"/></mask>'
        '<circle cx="84" cy="68" r="38" fill="#fff" fill-opacity=".28" mask="url(#match)"/>'
        '<circle cx="44" cy="68" r="38" fill="none" {s}/>'
        '<circle cx="84" cy="68" r="38" fill="none" {s}/>'
        '<circle cx="27" cy="56" r="7" fill="none" {s}/>'
        '<path d="M15,87 V84 A12,12 0 0 1 39,84 V87" fill="none" {s}/>'
        '<circle cx="101" cy="56" r="7" fill="none" {s}/>'
        '<path d="M89,87 V84 A12,12 0 0 1 113,84 V87" fill="none" {s}/>'
        '<path d="M101,75 L98,80 L101,88 L104,80 Z" fill="#fff"/>'
        '<path d="M56,69 L62,75 L72,63" fill="none" {s}/>'
        + sparkle(112, 18, 9) + sparkle(124, 34, 4)
    )),
}


def svg(name, size=128):
    body = ICONS[name][1].format(s=STROKE, soft=SOFT)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 136 136" width="%d" height="%d">%s</svg>'
            % (size, size, body))


def preview_html():
    cards = []
    for name, (label, _) in ICONS.items():
        cards.append('<div class="c"><img src="%s"><div class="t">%s</div></div>'
                     % (os.path.join(OUT, name + ".png"), label))
    return ('<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>'
            "@font-face { font-family: SSTB; src: url('%s/SST-Arabic-Bold.ttf'); }"
            "html,body{margin:0;width:1600px;height:900px;overflow:hidden}"
            "body{background:url('%s') center 55%%/1600px auto;font-family:SSTB,sans-serif;color:#fff}"
            ".g{display:grid;grid-template-columns:repeat(4,1fr);gap:40px 30px;padding:70px 60px}"
            ".c{display:flex;flex-direction:column;align-items:center;text-align:center}"
            ".c img{width:220px;height:220px}"
            ".t{margin-top:18px;font-size:30px;line-height:1.35;max-width:300px}"
            '</style></head><body><div class="g">%s</div></body></html>' % (FONTS, BG, "".join(cards)))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    jobs = []
    for name in ICONS:
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(svg(name) + "\n")
        html = os.path.join(TMP, name + ".html")
        with open(html, "w") as f:
            f.write('<!doctype html><html><body style="margin:0;background:transparent">%s</body></html>'
                    % svg(name, 1024))
        jobs.append(dict(html=html, out=os.path.join(OUT, name + ".png"), w=1024, h=1024, transparent=True))
    job_file = os.path.join(TMP, "jobs.json")
    with open(job_file, "w") as f:
        json.dump(jobs, f)
    subprocess.run(["node", os.path.join(ROOT, "scripts", "render_html.js"), job_file], check=True)

    html = os.path.join(TMP, "preview.html")
    with open(html, "w") as f:
        f.write(preview_html())
    png = os.path.join(TMP, "preview.png")
    with open(job_file, "w") as f:
        json.dump([dict(html=html, out=png, w=1600, h=900)], f)
    subprocess.run(["node", os.path.join(ROOT, "scripts", "render_html.js"), job_file], check=True)
    from PIL import Image
    Image.open(png).convert("RGB").save(os.path.join(OUT, "preview.jpg"), quality=92)


if __name__ == "__main__":
    main()
