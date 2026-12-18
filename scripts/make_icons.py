"""White line icons for the pavilion: training, empowerment, guidance.

One style for the three: rounded 6px strokes on a 128 grid, a soft 20% white fill on
the main shape and a solid four-point sparkle as the accent. Writes SVG and a 1024px
transparent PNG of each to output/icons/, and a preview on the brand background.

    python scripts/make_icons.py
"""
import json
import os
import subprocess

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "icons")
TMP = os.path.join(ROOT, "build", "icons")

STROKE = 'stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"'
SOFT = 'fill="#fff" fill-opacity=".2"'


def sparkle(cx, cy, r):
    return ('<path d="M{x},{t} Q{x},{y} {rr},{y} Q{x},{y} {x},{b} Q{x},{y} {l},{y} Q{x},{y} {x},{t} Z" '
            'fill="#fff"/>').format(x=cx, y=cy, t=cy - r, b=cy + r, l=cx - r, rr=cx + r)


ICONS = {
    # 1 Training: a trainer pointing at a board with a rising chart.
    "training": (
        '<rect x="40" y="14" width="78" height="58" rx="9" {soft} {s}/>'
        '<polyline points="53,58 67,45 80,52 102,30" fill="none" {s}/>'
        '<polyline points="90,30 102,30 102,42" fill="none" {s}/>'
        '<path d="M66,72 L60,96 M92,72 L98,96" fill="none" {s}/>'
        '<circle cx="24" cy="56" r="11" fill="none" {s}/>'
        '<path d="M5,114 V104 A19,19 0 0 1 43,104 V114" fill="none" {s}/>'
        '<path d="M37,88 L55,66" fill="none" {s}/>'
        + sparkle(108, 106, 10) + sparkle(121, 88, 5)
    ),
    # 2 Empowerment: a rocket taking off, with speed lines.
    "empowerment": (
        '<g transform="rotate(45 64 64)">'
        '<path d="M64,12 C81,25 87,46 84,80 L44,80 C41,46 47,25 64,12 Z" {soft} {s}/>'
        '<circle cx="64" cy="47" r="9" fill="none" {s}/>'
        '<path d="M44,60 L30,76 V94 L45,84 Z M84,60 L98,76 V94 L83,84 Z" {soft} {s}/>'
        '<path d="M54,88 C55,99 59,106 64,114 C69,106 73,99 74,88 Z" fill="#fff"/>'
        '</g>'
        '<path d="M8,120 L20,108 M36,118 L44,110 M6,98 L14,90" fill="none" {s}/>'
        + sparkle(25, 26, 10) + sparkle(43, 10, 5) + sparkle(106, 98, 7)
    ),
    # 3 Guidance: a compass, needle pointing up and to the right.
    "guidance": (
        '<circle cx="64" cy="16" r="6" fill="none" {s}/>'
        '<circle cx="64" cy="70" r="46" {soft} {s}/>'
        '<path d="M64,32 V38 M64,102 V108 M26,70 H32 M96,70 H102" fill="none" {s}/>'
        '<polygon points="85.2,48.8 70.4,76.4 57.6,63.6" fill="#fff" {s}/>'
        '<polygon points="42.8,91.2 70.4,76.4 57.6,63.6" fill="none" {s}/>'
        + sparkle(110, 22, 10) + sparkle(122, 42, 5)
    ),
}


def svg(name, size=128):
    body = ICONS[name].format(s=STROKE, soft=SOFT)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 136 136" width="%d" height="%d">%s</svg>'
            % (size, size, body))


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

    # Preview on the brand background.
    bg = Image.open(os.path.join(ROOT, "source", "background", "liqaat_bg_1200x2000.jpg")).convert("RGB")
    bg = bg.resize((1500, 2500)).crop((0, 600, 1500, 1100))
    for i, name in enumerate(ICONS):
        ic = Image.open(os.path.join(OUT, name + ".png")).resize((300, 300), Image.LANCZOS)
        bg.paste(ic, (1500 - 100 - (i + 1) * 300 - i * 150, 100), ic)
    bg.save(os.path.join(OUT, "preview.jpg"), quality=92)


if __name__ == "__main__":
    main()
