"""SVG layers in the Liqaat Al-Qassim 26 identity.

Each variant gets two layers at the photo's own size:
  back  - opaque: brand gradient, light streaks, neon crosses, triangles
  front - transparent: haze, glass cross and small accents drawn over the people
"""

W, H = 1333, 2000

# Brand palette, sampled from the Liqaat 26 reference designs.
BLUE_DEEP = "#00507f"
BLUE = "#0a5c95"
TEAL = "#037477"
GREEN = "#10ad6c"
MINT = "#74d3a9"
SAND = "#c9a56e"
ORANGE = "#e27a2a"
ORANGE_DEEP = "#cc783e"
MAUVE = "#8e8085"
STEEL = "#3d779c"
NEON_CYAN = "#3ff6e8"
NEON_GREEN = "#38f59a"
NEON_BLUE = "#21a8ff"
NEON_ORANGE = "#ff7d1f"


def pinwheel_cross(cx, cy, u):
    """Staggered 'pinwheel' cross: a 2x2 core with four offset 1x1 arms (Liqaat neon cross)."""
    pts = [(2, 0), (3, 0), (3, 1), (4, 1), (4, 2), (3, 2), (3, 3), (2, 3), (2, 4),
           (1, 4), (1, 3), (0, 3), (0, 2), (1, 2), (1, 1), (2, 1)]
    return " ".join(f"{cx + (x - 2) * u:.1f},{cy + (y - 2) * u:.1f}" for x, y in pts)


def stepped_cross(cx, cy, c):
    """Symmetric Najdi stepped cross (the orange cross in the services poster)."""
    a, b = 0.27 * c, 0.63 * c
    q = [(-a, -c), (a, -c), (a, -b), (b, -b), (b, -a), (c, -a), (c, a), (b, a), (b, b),
         (a, b), (a, c), (-a, c), (-a, b), (-b, b), (-b, a), (-c, a), (-c, -a), (-b, -a),
         (-b, -b), (-a, -b)]
    return " ".join(f"{cx + x:.1f},{cy + y:.1f}" for x, y in q)


def triangle(cx, cy, s, direction):
    """Equilateral-ish triangle of side s pointing up/down/left/right."""
    h = s * 0.866
    if direction == "up":
        p = [(cx, cy - h * 2 / 3), (cx + s / 2, cy + h / 3), (cx - s / 2, cy + h / 3)]
    elif direction == "down":
        p = [(cx, cy + h * 2 / 3), (cx - s / 2, cy - h / 3), (cx + s / 2, cy - h / 3)]
    elif direction == "right":
        p = [(cx + h * 2 / 3, cy), (cx - h / 3, cy + s / 2), (cx - h / 3, cy - s / 2)]
    else:
        p = [(cx - h * 2 / 3, cy), (cx + h / 3, cy - s / 2), (cx + h / 3, cy + s / 2)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


DEFS = f"""
<defs>
  <filter id="soft" x="-60%" y="-60%" width="220%" height="220%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="150"/>
  </filter>
  <filter id="softer" x="-60%" y="-60%" width="220%" height="220%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="60"/>
  </filter>
  <filter id="beam" x="-60%" y="-60%" width="220%" height="220%" color-interpolation-filters="sRGB">
    <feGaussianBlur stdDeviation="28"/>
  </filter>
  <filter id="neon" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB">
    <feGaussianBlur in="SourceGraphic" stdDeviation="2.5" result="b1"/>
    <feGaussianBlur in="SourceGraphic" stdDeviation="9" result="b2"/>
    <feGaussianBlur in="SourceGraphic" stdDeviation="22" result="b3"/>
    <feMerge>
      <feMergeNode in="b3"/><feMergeNode in="b3"/><feMergeNode in="b2"/>
      <feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
  <filter id="streakglow" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
    <feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b1"/>
    <feGaussianBlur in="SourceGraphic" stdDeviation="10" result="b2"/>
    <feMerge><feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="dot" x="-300%" y="-300%" width="700%" height="700%">
    <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <linearGradient id="darktri" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0f8a5c"/><stop offset="1" stop-color="#06513d"/>
  </linearGradient>
  <linearGradient id="bluetri" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0b3f6e"/><stop offset="1" stop-color="#062a4a"/>
  </linearGradient>
</defs>
"""


def streak(i, x1, y1, x2, y2, width, color, opacity, glow=True, stops=None):
    stops = stops or [(0, 0), (0.22, 1), (0.6, 0.85), (1, 0)]
    gid = f"sg{i}"
    st = "".join(f'<stop offset="{o}" stop-color="{color}" stop-opacity="{a}"/>' for o, a in stops)
    filt = ' filter="url(#streakglow)"' if glow else ""
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" '
            f'x2="{x2}" y2="{y2}">{st}</linearGradient>'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="url(#{gid})" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{opacity}"{filt}/>')


def gradient_streak(i, x1, y1, x2, y2, width, colors, opacity):
    """Streak whose colour shifts along its length (the orange-to-violet ray)."""
    gid = f"gg{i}"
    st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in colors)
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" '
            f'x2="{x2}" y2="{y2}">{st}</linearGradient>'
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="url(#{gid})" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{opacity}" '
            f'filter="url(#streakglow)"/>')


def neon_poly(points, color, width=5, opacity=1.0):
    return (f'<g opacity="{opacity}" filter="url(#neon)">'
            f'<polygon points="{points}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="miter"/>'
            f'<polygon points="{points}" fill="none" stroke="#eafffd" stroke-width="{width * 0.35:.1f}" '
            f'stroke-linejoin="miter" opacity="0.85"/></g>')


def faint_poly(points, color="#d8efc0", width=2, opacity=0.45):
    return (f'<polygon points="{points}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="miter" opacity="{opacity}"/>')


def back_svg(v):
    cx = v["people_cx"]
    gy = v.get("glow_cy", 1300)
    p = []
    p.append(f'<rect width="{W}" height="{H}" fill="{BLUE_DEEP}"/>')
    # Brand gradient built from large blurred colour fields.
    p.append('<g filter="url(#soft)">')
    p.append(f'<ellipse cx="1180" cy="620" rx="640" ry="760" fill="{GREEN}"/>')
    p.append(f'<ellipse cx="760" cy="330" rx="300" ry="340" fill="{TEAL}" opacity="0.8"/>')
    p.append(f'<ellipse cx="80" cy="160" rx="520" ry="560" fill="{BLUE_DEEP}"/>')
    p.append(f'<ellipse cx="1400" cy="1380" rx="230" ry="420" fill="#1f6d8e" opacity="0.85"/>')
    p.append(f'<ellipse cx="-60" cy="1470" rx="430" ry="640" fill="{ORANGE}"/>')
    p.append(f'<ellipse cx="330" cy="1220" rx="270" ry="300" fill="{SAND}" opacity="0.8"/>')
    p.append(f'<ellipse cx="{cx}" cy="{gy}" rx="430" ry="440" fill="{MINT}" opacity="0.9"/>')
    p.append(f'<ellipse cx="1290" cy="1960" rx="660" ry="500" fill="{BLUE}"/>')
    p.append(f'<ellipse cx="560" cy="2060" rx="420" ry="260" fill="{STEEL}"/>')
    p.append(f'<ellipse cx="20" cy="2010" rx="320" ry="260" fill="{ORANGE_DEEP}"/>')
    p.append(f'<ellipse cx="260" cy="1900" rx="220" ry="200" fill="{MAUVE}" opacity="0.6"/>')
    p.append('</g>')
    # Diagonal light sheen along the main ray.
    p.append('<g filter="url(#softer)">'
             '<ellipse cx="560" cy="700" rx="110" ry="900" transform="rotate(-30 560 700)" '
             'fill="#c8fff0" opacity="0.13"/></g>')
    # Light streaks (top-left to bottom-right, like the Liqaat banners).
    p.append('<g style="mix-blend-mode:screen">')
    p.append('<polygon points="70,-40 190,-40 1080,1500 960,1500" fill="#ffffff" opacity="0.07" '
             'filter="url(#beam)"/>')
    p.append(streak(1, 120, -40, 1000, 1500, 3, "#ffffff", 0.95))
    p.append(streak(2, 340, -40, 1260, 1560, 2, "#bdfcff", 0.5))
    p.append(streak(3, 860, -40, 1420, 930, 2.6, "#e8ffff", 0.85))
    p.append(streak(4, 570, -40, 1420, 1430, 1.2, "#ffffff", 0.3, glow=False))
    p.append(streak(5, 1060, -40, 1420, 600, 1.2, "#ffffff", 0.35, glow=False))
    p.append(gradient_streak(6, -40, 210, 540, 1220, 3,
                             [(0, "#ffb15c", 0), (0.15, "#ff9a3c", 1), (0.55, "#c48cff", 0.9),
                              (1, "#8f7bff", 0)], 0.9))
    p.append(streak(7, -40, 520, 330, 1160, 1.4, "#ffd0a0", 0.35, glow=False))
    p.append('</g>')
    # Sparkles on the rays.
    for x, y, r, o in v.get("sparkles", [(420, 470, 2.6, 0.9), (700, 950, 2.2, 0.7),
                                         (1130, 520, 2.4, 0.8), (240, 650, 2, 0.6)]):
        p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" opacity="{o}" filter="url(#dot)"/>')
    # Faint stepped outlines and triangles (background texture of the identity).
    for x, y, c, o in v.get("faint_steps", []):
        p.append(faint_poly(stepped_cross(x, y, c), opacity=o))
    for x, y, u, o in v.get("faint_pinwheels", []):
        p.append(faint_poly(pinwheel_cross(x, y, u), color="#9be8c8", opacity=o))
    for x, y, s, d, o in v.get("faint_tris", []):
        p.append(faint_poly(triangle(x, y, s, d), color="#e1f3c9", width=2, opacity=o))
    for x, y, s, d, o in v.get("dark_tris", []):
        p.append(f'<polygon points="{triangle(x, y, s, d)}" fill="url(#darktri)" opacity="{o}"/>')
    # Big orange stepped cross (behind the people).
    if "orange_cross" in v:
        x, y, c = v["orange_cross"]
        p.append(neon_poly(stepped_cross(x, y, c), NEON_ORANGE, width=7, opacity=0.95))
    # Cyan neon pinwheel cross.
    if "neon_cross" in v:
        x, y, u = v["neon_cross"]
        p.append(neon_poly(pinwheel_cross(x, y, u), NEON_CYAN, width=5.5))
        # small dark triangle inside, as in the reference
        p.append(f'<polygon points="{triangle(x + u * 0.55, y + u * 0.2, u * 0.55, "right")}" '
                 f'fill="url(#darktri)" opacity="0.75"/>')
    # Neon triangle cluster: green, blue, orange.
    if "tri_cluster" in v:
        x, y, s = v["tri_cluster"]
        p.append(f'<polygon points="{triangle(x + s * 1.05, y, s * 0.92, "down")}" fill="url(#bluetri)" opacity="0.9"/>')
        p.append(neon_poly(triangle(x, y, s, "right"), NEON_GREEN, width=4.5))
        p.append(neon_poly(triangle(x + s * 1.05, y, s * 0.92, "down"), NEON_BLUE, width=4.5))
        p.append(neon_poly(triangle(x + s * 0.55, y + s * 0.95, s * 0.95, "up"), NEON_ORANGE, width=4.5))
    return _wrap(p, opaque=True)


def front_svg(v):
    p = []
    # Glass cross in front of the lower area.
    if "glass_cross" in v:
        x, y, u = v["glass_cross"]
        pts = pinwheel_cross(x, y, u)
        p.append(f'<polygon points="{pts}" fill="#d9fff6" opacity="0.07"/>')
        p.append(f'<g filter="url(#streakglow)" opacity="0.75"><polygon points="{pts}" fill="none" '
                 f'stroke="#8ffff0" stroke-width="2.2"/></g>')
    for x, y, s, d, color in v.get("front_tris", []):
        p.append(neon_poly(triangle(x, y, s, d), color, width=4))
    return _wrap(p, opaque=False)


def _wrap(parts, opaque):
    bg = "" if not opaque else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}">{DEFS}{bg}{"".join(parts)}</svg>')


# Element placement for each photo. The top of every photo stays clear for text,
# as in the originals; elements sit around and behind the people.
VARIANTS = {
    "01_woman_man_laptop": dict(
        people_cx=790, glow_cy=1330,
        neon_cross=(655, 1005, 68),
        orange_cross=(1345, 1240, 225),
        tri_cluster=(215, 1075, 58),
        faint_steps=[(150, 1560, 72, 0.4)],
        faint_tris=[(470, 905, 44, "left", 0.5), (1210, 930, 40, "right", 0.45)],
        dark_tris=[(1125, 985, 70, "down", 0.55)],
        glass_cross=(1150, 1835, 62),
    ),
    "02_group_three": dict(
        people_cx=770, glow_cy=1330,
        neon_cross=(790, 985, 66),
        orange_cross=(-15, 1330, 225),
        tri_cluster=(1105, 975, 56),
        faint_steps=[(185, 960, 56, 0.38)],
        faint_tris=[(300, 925, 44, "left", 0.5), (560, 885, 34, "right", 0.4)],
        dark_tris=[(1260, 1180, 72, "down", 0.5)],
        glass_cross=(180, 1840, 60),
    ),
    "03_man": dict(
        people_cx=940, glow_cy=1360,
        neon_cross=(1175, 990, 68),
        orange_cross=(300, 1560, 215),
        tri_cluster=(500, 1080, 58),
        faint_steps=[(150, 1180, 66, 0.38)],
        faint_pinwheels=[(640, 1830, 44, 0.35)],
        faint_tris=[(820, 960, 42, "left", 0.45), (1250, 1260, 40, "right", 0.4)],
        dark_tris=[(330, 940, 72, "down", 0.5)],
        glass_cross=(470, 1850, 58),
    ),
    "04_woman_tablet": dict(
        people_cx=470, glow_cy=1360,
        neon_cross=(815, 1035, 66),
        orange_cross=(1110, 1560, 215),
        tri_cluster=(1000, 1270, 56),
        faint_steps=[(1210, 1050, 66, 0.38)],
        faint_tris=[(180, 960, 42, "left", 0.45), (520, 905, 38, "right", 0.4)],
        dark_tris=[(1180, 1340, 72, "down", 0.45)],
        glass_cross=(930, 1860, 58),
    ),
}
