"""يبني أيقونات المسارات الأربعة كـ SVG (شبكة 64×64، خطوط بيضاء)."""
import math, os, sys
OUT = os.path.dirname(os.path.abspath(__file__))
SW = 2.4  # سماكة الخط
# ألوان النسخة الملوّنة (أزرق لقاءات مفتّح عشان يبان فوق الخلفية الزرقاء)
ORANGE, BLUE = "#F08C3C", "#2F9BE3"
COLOR = False      # برتقالي + أزرق
ORANGE_ONLY = False  # برتقالي فقط (الأزرق يصير أبيض بدون تعبئة)
def fo(): return f' fill="{ORANGE}"' if (COLOR or ORANGE_ONLY) else ''
def fb(): return f' fill="{BLUE}"' if COLOR else ''
def so(): return f' stroke="{ORANGE}"' if (COLOR or ORANGE_ONLY) else ''
def sb(): return f' stroke="{BLUE}"' if COLOR else ''


def f(v): return f"{v:.2f}".rstrip('0').rstrip('.')

# ---------- 1) الحفر والتدخل في الآبار: برج حفر + بئر + رأس الحفر ----------
def drilling():
    L = lambda y: 21 + (46 - y) * 8 / 37
    R = lambda y: 43 - (46 - y) * 8 / 37
    p = []
    p.append('<path d="M6 46H58"/>')                                   # سطح الأرض
    p.append(f'<path d="M21 46L29 9M43 46L35 9"/>')                     # ساقا البرج
    p.append(f'<path d="M{f(L(34))} 34H{f(R(34))}M{f(L(22))} 22H{f(R(22))}"/>')
    p.append(f'<path d="M{f(L(34))} 34L{f(R(22))} 22M{f(R(34))} 34L{f(L(22))} 22"/>')
    p.append(f'<rect x="27" y="5" width="10" height="4" rx="1.5"{so()}{fo()}/>')     # التاج
    p.append('<path d="M32 9V46"/>')                                    # خط الحفر
    p.append(f'<path d="M32 50V53"{sb()}/>')
    p.append(f'<path d="M29 56H35L32 61Z"{so()}{fo()}/>')                           # رأس الحفر
    p.append(f'<rect x="47" y="38" width="9" height="8" rx="1.5"{fb()}/>')     # وحدة التدخل
    p.append('<path d="M43 42H47"/>')
    return p

# ---------- 2) الهندسة الكهربائية والميكانيكية: ترس + برق ----------
def gear_path(cx, cy, n=8, ro=24, ri=19.5, ta=8, ba=13):
    d = []
    step = 360 / n
    for i in range(n):
        c = i * step - 90
        pts = [(ri, c - step / 2), (ri, c - ba), (ro, c - ta), (ro, c + ta), (ri, c + ba)]
        for j, (r, a) in enumerate(pts):
            x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
            if i == 0 and j == 0: d.append(f"M{f(x)} {f(y)}")
            elif j in (1,):  d.append(f"A{ri} {ri} 0 0 1 {f(x)} {f(y)}")
            elif j == 3:     d.append(f"A{ro} {ro} 0 0 1 {f(x)} {f(y)}")
            else:            d.append(f"L{f(x)} {f(y)}")
    a0 = -90 - step / 2 + 360
    d.append(f"A{ri} {ri} 0 0 1 {f(cx + ri*math.cos(math.radians(a0)))} {f(cy + ri*math.sin(math.radians(a0)))}Z")
    return " ".join(d)

def elec_mech():
    inner = [f'<circle cx="32" cy="32" r="14.5" fill="{BLUE}" stroke="none"/>'] if COLOR else []
    return [f'<path d="{gear_path(32, 32)}"/>'] + inner + [
            f'<path d="M35 18.5L25.5 33.5H31.5L29.5 45.5L39 30H32.8L35 18.5Z"{so()}{fo()}/>']

# ---------- 3) الأتمتة الصناعية: ذراع روبوتية تلتقط صندوقًا ----------
def edge(p, q, r):  # نقطة على حافة دائرة مركزها p باتجاه q
    dx, dy = q[0]-p[0], q[1]-p[1]; L = math.hypot(dx, dy)
    return p[0] + dx/L*r, p[1] + dy/L*r

def automation():
    return ['<g transform="translate(0 -2.5)">'] + _automation() + ['</g>']

def _automation():
    j1, r1 = (23, 39.5), 5
    j2, r2 = (40, 19), 4
    w, rw = (51, 29), 2.6
    a1, a2 = edge(j1, j2, r1), edge(j2, j1, r2)
    b1, b2 = edge(j2, w, r2), edge(w, j2, rw)
    return [
        f'<rect x="9" y="52" width="28" height="6" rx="2"{fb()}/>',
        '<path d="M16 52L18.5 44.5H27.5L30 52"/>',
        f'<circle cx="{j1[0]}" cy="{j1[1]}" r="{r1}"{fo()}/>',
        f'<circle cx="{j1[0]}" cy="{j1[1]}" r="1.2" fill="#fff" stroke="none"/>',
        f'<path d="M{f(a1[0])} {f(a1[1])}L{f(a2[0])} {f(a2[1])}"/>',
        f'<circle cx="{j2[0]}" cy="{j2[1]}" r="{r2}"{fo()}/>',
        f'<path d="M{f(b1[0])} {f(b1[1])}L{f(b2[0])} {f(b2[1])}"/>',
        f'<circle cx="{w[0]}" cy="{w[1]}" r="{rw}"{fo()}/>',
        '<path d="M51 31.6V34M46.5 34H55.5M47.5 34L46.5 39.5M54.5 34L55.5 39.5"/>',
        f'<rect x="45.5" y="44" width="11" height="8.5" rx="1.5"{fb()}/>',
        '<path d="M51 44V47"/>',
    ]

# ---------- 4) الطاقة المتجددة: توربين رياح + شمس + لوح شمسي ----------
def renewable():
    hub = (27, 23)
    blade = "M3.6 0C8 -4.3 15.5 -3.4 19.5 0C15.5 1.7 8 2.4 3.6 0Z"
    p = ['<path d="M6 58H58"/>',
         '<path d="M24 58L26 27M30 58L28 27"/>',
         f'<circle cx="{hub[0]}" cy="{hub[1]}" r="3"{fo()}/>']
    for ang in (-90, 30, 150):
        p.append(f'<path transform="translate({hub[0]} {hub[1]}) rotate({ang})" d="{blade}"/>')
    sx, sy, sr = 51, 12, 4.2
    p.append(f'<circle cx="{sx}" cy="{sy}" r="{sr}"{so()}{fo()}/>')
    rays = []
    for k in range(8):
        a = math.radians(k * 45)
        rays.append(f"M{f(sx+7*math.cos(a))} {f(sy+7*math.sin(a))}L{f(sx+9.3*math.cos(a))} {f(sy+9.3*math.sin(a))}")
    p.append(f'<path d="{"".join(rays)}"{so()}/>')
    p.append(f'<path d="M39 42H58L55 51H36Z"{fb()}/>')                        # اللوح الشمسي
    p.append('<path d="M48.5 42L45.5 51M37.5 46.5H56.5" stroke-width="1.7"/>')
    p.append('<path d="M45.5 51V58M41 58H50"/>')
    return p

# ---------- 5) تقنية الهندسة البحرية: سفينة على الموج + ترس ----------
def marine():
    p = ['<path d="M7 37H57L50.5 47.5H13.5Z"/>',                       # بدن السفينة
         '<rect x="17" y="27" width="17" height="10" rx="1.5"/>',       # البنية العلوية
         '<rect x="21" y="20" width="9" height="7" rx="1.2"/>',         # غرفة القيادة
         '<path d="M25.5 20V15"/>',                                      # الصاري
         '<path d="M38 37V29H44V37"/>',                                  # المدخنة
         '<path d="M21 32H24M27 32H30"/>']                              # نوافذ
    for x in (22, 30, 38, 46):                                          # فتحات البدن
        p.append(f'<circle cx="{x}" cy="42.3" r="1.25" fill="#fff" stroke="none"/>')
    wave = "M5 55" + "".join(" q4.5 -3.6 9 0" if i % 2 == 0 else " q4.5 3.6 9 0" for i in range(6))
    p.append(f'<path d="{wave}"/>')
    p.append(f'<path d="{gear_path(50, 16, n=8, ro=8, ri=6, ta=10, ba=15)}"/>')   # ترس الهندسة
    p.append('<circle cx="50" cy="16" r="2.4"/>')
    return p

# ---------- 6) الكهرباء: قابس كهربائي + برق ----------
def electricity():
    return ['<path d="M26 6.5V15M38 6.5V15"/>',                         # أسنان القابس
            '<path d="M19 15H45V25.5C45 32.7 39.2 38.5 32 38.5C24.8 38.5 19 32.7 19 25.5Z"/>',
            '<path d="M33.8 19L28 28.2H32.3L30.6 35L36.6 25.5H32.3Z"/>',  # البرق
            '<path d="M32 38.5V45C32 51 40 50.5 44 53C47 55 47.5 57.5 47.5 59.5"/>']  # السلك

ICONS = {
    "drilling":    ("الحفر والتدخل في الآبار", drilling),
    "elec-mech":   ("الهندسة الكهربائية والميكانيكية", elec_mech),
    "automation":  ("الأتمتة الصناعية", automation),
    "renewable":   ("الطاقة المتجددة", renewable),
    "marine":      ("تقنية الهندسة البحرية", marine),
    "electricity": ("الكهرباء", electricity),
}

def svg(parts, color="#FFFFFF", size=512):
    body = "\n  ".join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 64 64" '
            f'fill="none" stroke="{color}" stroke-width="{SW}" stroke-linecap="round" stroke-linejoin="round">\n  {body}\n</svg>\n')

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    COLOR = "--color" in sys.argv[1:]
    ORANGE_ONLY = "--orange" in sys.argv[1:]
    out = args[0] if args else OUT
    os.makedirs(out, exist_ok=True)
    for key, (name, fn) in ICONS.items():
        open(os.path.join(out, f"{key}.svg"), "w", encoding="utf-8").write(svg(fn()))
    print("ok", list(ICONS))
