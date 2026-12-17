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

# ---------- مسارات الهندسة البحرية: رمز التخصص + موجة بحرية تحت ----------
def wave_line(y=56):
    return "M5 %s" % y + "".join(" q4.5 -3.6 9 0" if i % 2 == 0 else " q4.5 3.6 9 0" for i in range(6))

def m_elec():   # كهرباء: قابس + برق
    return ['<path d="M26 5V13M38 5V13"/>',
            '<path d="M19 13H45V23C45 30.2 39.2 36 32 36C24.8 36 19 30.2 19 23Z"/>',
            '<path d="M33.8 17L28 26.2H32.3L30.6 33L36.6 23.5H32.3Z"/>',
            '<path d="M32 36V45"/>',
            f'<path d="{wave_line()}"/>']

def m_weld():   # لحام: مسدس لحام + شرر + خط لحام
    T = (21, 41.5); ang = math.radians(-50)
    u = (math.cos(ang), math.sin(ang)); n = (-u[1], u[0])
    P = lambda d, w: (T[0] + u[0]*d + n[0]*w, T[1] + u[1]*d + n[1]*w)
    pt = lambda q: f"{f(q[0])} {f(q[1])}"
    nozzle = f"M{pt(P(2.2,2.4))}L{pt(P(11,4.3))}L{pt(P(11,-4.3))}L{pt(P(2.2,-2.4))}Z"
    body = f"M{pt(P(12.8,3.7))}L{pt(P(33,3.7))}A3.7 3.7 0 0 0 {pt(P(33,-3.7))}L{pt(P(12.8,-3.7))}Z"
    trig = f"M{pt(P(19,3.7))}L{pt(P(21.5,8))}L{pt(P(25,3.7))}"
    e = P(36.7, 0)
    hose = f"M{pt(e)}C{f(e[0]+3)} {f(e[1]-3)} {f(e[0]+6)} {f(e[1]-1)} {f(e[0]+9)} {f(e[1]-4)}"
    sparks, S = [], (T[0], T[1] + 1.5)
    for a_deg in (180, 208, 236, 264):
        a_ = math.radians(a_deg)
        sparks.append(f"M{f(S[0]+4.5*math.cos(a_))} {f(S[1]+4.5*math.sin(a_))}L{f(S[0]+10.5*math.cos(a_))} {f(S[1]+10.5*math.sin(a_))}")
    return [f'<path d="{nozzle}"/>', f'<path d="{body}"/>', f'<path d="{trig}"/>', f'<path d="{hose}"/>',
            f'<path d="M{pt(T)}L{pt(P(2.2,0))}"/>',
            f'<path d="{"".join(sparks)}"/>',
            '<circle cx="8" cy="36" r="1.2" fill="#fff" stroke="none"/>',
            '<circle cx="11.5" cy="29.5" r="1.2" fill="#fff" stroke="none"/>',
            '<path d="M6 46H58"/>',
            '<path d="M27 46a2.6 2.6 0 0 1 5.2 0a2.6 2.6 0 0 1 5.2 0a2.6 2.6 0 0 1 5.2 0a2.6 2.6 0 0 1 5.2 0"/>',
            f'<path d="{wave_line()}"/>']

def m_pipe():   # أنابيب: أنبوب بكوع + صمام بعجلة
    return ['<path d="M8 21H14M24 21H29M32 21H38M8 29H14M24 29H29M32 29H38"/>',
            '<path d="M38 21A12 12 0 0 1 50 33M38 29A4 4 0 0 1 42 33"/>',
            '<path d="M42 33V44M50 33V44"/>',
            '<rect x="39" y="44" width="14" height="3.6" rx="1"/>',
            '<rect x="4.5" y="18" width="3.6" height="14" rx="1"/>',
            '<rect x="29" y="18" width="3" height="14" rx="1"/>',
            '<rect x="14" y="18" width="10" height="14" rx="2"/>',
            '<path d="M19 18V12.5"/>',
            '<circle cx="19" cy="8" r="4.5"/>',
            '<path d="M19 3.5V12.5M14.5 8H23.5"/>',
            f'<path d="{wave_line()}"/>']

# ---------- مسارات التعدين ----------
def mn_surface():   # التعدين فوق سطح الأرض: شاحنة تعدين محمّلة بالخام + شمس
    sx, sy = 54, 9.5
    rays = "".join(f"M{f(sx+5.6*math.cos(math.radians(k*45)))} {f(sy+5.6*math.sin(math.radians(k*45)))}"
                   f"L{f(sx+7.6*math.cos(math.radians(k*45)))} {f(sy+7.6*math.sin(math.radians(k*45)))}"
                   for k in range(8))
    return ['<path d="M8 37.5L4 19H40L36 37.5"/>',                               # صندوق الحمولة
            '<path d="M7.5 19C8.5 13.5 13 11.5 16.5 14C18.5 9 26.5 8.5 29.5 13.5C32.5 11.5 36.5 13 36.5 19"/>',  # الخام
            '<path d="M41 37.5V25.5H49L54 31.5V37.5"/>',                         # الكابينة
            '<path d="M44 28.5H48L50.2 31.3H44Z" stroke-width="1.7"/>',          # النافذة
            '<path d="M5 37.5H57"/>',                                             # الشاسيه
            '<circle cx="16.5" cy="45" r="7.5"/>', '<circle cx="46.5" cy="45" r="7.5"/>',
            '<circle cx="16.5" cy="45" r="2.2"/>', '<circle cx="46.5" cy="45" r="2.2"/>',
            '<path d="M3 57H61"/>',                                               # سطح الأرض
            f'<circle cx="{sx}" cy="{sy}" r="2.8"/>', f'<path d="{rays}"/>']

def mn_underground():   # الحفر تحت سطح الأرض: جبل فيه نفق منجم وعربة خام
    return ['<path d="M3 56L24 15L34 26.5L43 16.5L61 56"/>',                  # الجبل بقمّتين
            '<path d="M3 56H61"/>',
            '<path d="M20.5 56V43A11.5 11.5 0 0 1 43.5 43V56"/>',                 # فتحة النفق
            '<path d="M25.2 44.5H38.8L36.8 51H27.2Z"/>',                          # عربة المنجم
            '<path d="M26.4 44.5C27.2 41.6 30 41.1 31.6 43C33 40.6 36.6 41.3 37.6 44.5"/>',  # الخام
            '<circle cx="29" cy="53.3" r="1.6"/>', '<circle cx="35" cy="53.3" r="1.6"/>']

def mn_explore():   # استكشاف المعادن: عدسة مكبّرة فوق حجر كريم + بريق
    c, r = (26, 26), 16
    return [f'<circle cx="{c[0]}" cy="{c[1]}" r="{r}"/>',
            f'<g transform="translate({f(c[0]+r*0.7071)} {f(c[1]+r*0.7071)}) rotate(-45)">'
            '<path d="M0 0V3.5"/><rect x="-3.4" y="3.5" width="6.8" height="18" rx="3.4"/></g>',
            '<path d="M18.5 23L22.5 17.5H29.5L33.5 23L26 33.5Z"/>',              # الحجر الكريم
            '<path d="M18.5 23H33.5M24.2 23L26 17.5L27.8 23M24.2 23L26 33.5L27.8 23" stroke-width="1.7"/>',
            '<path d="M52 4.5V13.5M47.5 9H56.5"/>',                                # بريق
            '<path d="M58 18.5V22.5M56 20.5H60" stroke-width="1.8"/>']

def mn_maint():   # الصيانة الميكانيكية والكهربائية: مفتاح ربط ومفك متقاطعان + برق
    wrench = ("M-22 -3L10.58 -3A8 8 0 0 1 24.55 -4.59L19.5 -2.4L19.5 2.4L24.55 4.59"
              "A8 8 0 0 1 10.58 3L-22 3A3 3 0 0 1 -22 -3Z")
    sd = ['<rect x="-25" y="-4.6" width="18" height="9.2" rx="3.2"/>',              # مقبض المفك
          '<path d="M-21 0H-11" stroke-width="1.7"/>',
          '<path d="M-7 0H19.5"/>',                                                   # الساق
          '<path d="M19.5 -2.1H22.5L25 0L22.5 2.1H19.5Z" stroke-width="1.9"/>']        # الرأس
    return ['<defs><mask id="cut" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64">'
            '<rect width="64" height="64" fill="#fff" stroke="none"/>'
            f'<path transform="translate(32 32) rotate(-45)" d="{wrench}" fill="#000" stroke="#000" stroke-width="7"/>'
            '</mask></defs>',
            '<g mask="url(#cut)"><g transform="translate(32 32) rotate(-135)">' + "".join(sd) + '</g></g>',
            f'<path transform="translate(32 32) rotate(-45)" d="{wrench}"/>',
            '<path d="M34.2 3.5L27.6 13.6H32.2L30.4 21.5L37 11.4H32.4Z"/>']            # البرق

# ---------- مسارات سلاسل الإمداد ----------
def lg_supply():   # إدارة سلاسل الإمداد واللوجستيات: شاحنة + مسار منقّط + دبوس موقع
    return ['<rect x="5" y="27" width="31" height="19" rx="2"/>',                  # صندوق الشاحنة
            '<path d="M36 31H47L54 38.5V46H36"/>',                                  # الكابينة
            '<path d="M40 34.5H46L49.5 38.5H40Z" stroke-width="1.7"/>',
            '<circle cx="15" cy="49" r="4.6"/>', '<circle cx="45" cy="49" r="4.6"/>',
            '<path d="M8 18C16 9 26 20 34 13S44 10 46 12" stroke-dasharray="0.1 4.6"/>',   # المسار
            '<path d="M52 23C52 23 45.5 16.8 45.5 12.2A6.5 6.5 0 0 1 58.5 12.2C58.5 16.8 52 23 52 23Z"/>',
            '<circle cx="52" cy="12.3" r="2"/>']

def lg_warehouse():   # إدارة المستودعات والمخزون: مستودع + صناديق مرصوصة
    return ['<path d="M4 24L32 9L60 24"/>',                                       # السقف
            '<path d="M9 21.5V56M55 21.5V56M4 56H60"/>',                          # الجدران والأرض
            '<rect x="17" y="43" width="14" height="13" rx="1.2"/>',
            '<rect x="33" y="43" width="14" height="13" rx="1.2"/>',
            '<rect x="25" y="28" width="14" height="13" rx="1.2"/>',
            '<path d="M24 43V47.5M40 43V47.5M32 28V32.5" stroke-width="1.8"/>']   # شريط الكراتين

def lg_customs():   # وساطة الشحن والتخليص الجمركي: حاوية شحن + مستند معتمد
    return ['<rect x="5" y="34" width="40" height="21" rx="1.5"/>',              # الحاوية
            '<path d="M12 38.5V50.5M18.5 38.5V50.5M25 38.5V50.5M31.5 38.5V50.5M38 38.5V50.5" stroke-width="1.8"/>',
            '<path d="M38 26V8.5A2 2 0 0 1 40 6.5H51L58 13.5V31A2 2 0 0 1 56 33H49"/>',   # المستند
            '<path d="M51 6.5V13.5H58"/>',
            '<path d="M42.5 21L46.5 25L54 16.5"/>']                                  # علامة الاعتماد

def lg_ai():   # الذكاء الاصطناعي والأتمتة في سلاسل التوريد: شريحة ذكية بداخلها طرد
    p = ['<rect x="15" y="15" width="34" height="34" rx="4"/>']
    pins = []
    for c in (24, 32, 40):
        pins.append(f"M{c} 15V8M{c} 49V56M15 {c}H8M49 {c}H56")
    p.append(f'<path d="{"".join(pins)}"/>')
    for (x, y) in ((24, 8), (40, 56), (8, 40), (56, 24)):                     # نقاط طرفية
        p.append(f'<circle cx="{x}" cy="{y}" r="1.6" fill="#fff" stroke="none"/>')
    p.append('<path d="M32 22.5L40.5 27.2V36.8L32 41.5L23.5 36.8V27.2Z"/>')        # الطرد
    p.append('<path d="M23.5 27.2L32 32L40.5 27.2M32 32V41.5" stroke-width="1.9"/>')
    return p

# ---------- مسارات الضيافة والسياحة ----------
def star_path(cx, cy, ro, ri):
    pts = []
    for k in range(10):
        r = ro if k % 2 == 0 else ri
        a = math.radians(-90 + k * 36)
        pts.append(f"{f(cx + r*math.cos(a))} {f(cy + r*math.sin(a))}")
    return "M" + "L".join(pts) + "Z"

def hs_hotel():   # إدارة الفنادق والمطاعم: غطاء تقديم + نجوم الفندق
    return ['<path d="M10 46A22 22 0 0 1 54 46"/>',                              # القبة
            '<path d="M5 50H59"/>',                                                # الصحن
            '<path d="M28.5 21.5H35.5M32 21.5V24"/>',                              # المقبض
            '<path d="M18 40A15 15 0 0 1 24.5 30.5" stroke-width="1.8"/>',         # لمعة
            f'<path d="{star_path(20, 10, 4.2, 1.9)}" stroke-width="1.7"/>',
            f'<path d="{star_path(32, 7.5, 4.6, 2.1)}" stroke-width="1.7"/>',
            f'<path d="{star_path(44, 10, 4.2, 1.9)}" stroke-width="1.7"/>']

def hs_culinary():   # فنون الطهي: قبعة الشيف
    return ['<g transform="translate(0 3)">', '<path d="M20 41V33.5C13.5 32.5 9.5 27.5 10.5 21.5C11.5 15.5 17 12.5 22.5 13.8'
            'C24.5 8.5 28.5 6 32 6C35.5 6 39.5 8.5 41.5 13.8C47 12.5 52.5 15.5 53.5 21.5'
            'C54.5 27.5 50.5 32.5 44 33.5V41"/>',
            '<rect x="19" y="41" width="26" height="12" rx="2"/>',                 # الحزام
            '<path d="M27 30V41M37 30V41" stroke-width="1.8"/>', '</g>']           # الطيّات

def hs_tourism():   # إدارة السياحة: خريطة مطوية + دبوس موقع
    pin = "M32 38C32 38 23.5 27.5 23.5 17.5A8.5 8.5 0 0 1 40.5 17.5C40.5 27.5 32 38 32 38Z"
    return ['<defs><mask id="pincut" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64">'
            '<rect width="64" height="64" fill="#fff" stroke="none"/>'
            f'<path d="{pin}" fill="#000" stroke="#000" stroke-width="7"/></mask></defs>',
            '<g mask="url(#pincut)"><path d="M5 28L21 22L43 28L59 22V52L43 58L21 52L5 58Z"/>'
            '<path d="M21 22V52M43 28V58"/></g>',
            f'<path d="{pin}"/>', '<circle cx="32" cy="17.5" r="3.2"/>']

def hs_events():   # إدارة الفعاليات والمؤتمرات والمعارض: شاشة عرض + منصّة + مايك
    return ['<rect x="8" y="5" width="48" height="24" rx="2.5"/>',               # الشاشة
            '<path d="M15 23L23 16.5L30 20.5L40 11.5" stroke-width="2"/>',          # رسم بياني
            '<path d="M35.5 11.5H40V16" stroke-width="2"/>',
            '<path d="M20 38H44"/>',                                               # سطح المنصّة
            '<path d="M23 38L25.5 56H38.5L41 38"/>',                               # جسم المنصّة
            '<path d="M17 59H47"/>',
            '<path d="M35 38L38.4 34.8"/>', '<circle cx="39.7" cy="33.4" r="1.7"/>',  # المايك
            f'<path d="{star_path(32, 46.5, 3.6, 1.6)}" stroke-width="1.6"/>']

ICONS = {
    "drilling":    ("الحفر والتدخل في الآبار", drilling),
    "elec-mech":   ("الهندسة الكهربائية والميكانيكية", elec_mech),
    "automation":  ("الأتمتة الصناعية", automation),
    "renewable":   ("الطاقة المتجددة", renewable),
    "marine":      ("تقنية الهندسة البحرية", marine),
    "electricity": ("الكهرباء", electricity),
    "m-elec":      ("تقنية الهندسة البحرية – الكهرباء", m_elec),
    "m-weld":      ("تقنية الهندسة البحرية – اللحام", m_weld),
    "m-pipe":      ("تقنية الهندسة البحرية – الأنابيب", m_pipe),
    "mn-surface":  ("التعدين فوق سطح الأرض", mn_surface),
    "mn-underground": ("الحفر تحت سطح الأرض", mn_underground),
    "mn-explore":  ("استكشاف المعادن", mn_explore),
    "mn-maint":    ("الصيانة الميكانيكية والكهربائية", mn_maint),
    "lg-supply":   ("إدارة سلاسل الإمداد واللوجستيات", lg_supply),
    "lg-warehouse": ("إدارة المستودعات والمخزون", lg_warehouse),
    "lg-customs":  ("وساطة الشحن والتخليص الجمركي", lg_customs),
    "lg-ai":       ("الذكاء الاصطناعي والأتمتة في سلاسل التوريد", lg_ai),
    "hs-hotel":    ("إدارة الفنادق والمطاعم", hs_hotel),
    "hs-culinary": ("فنون الطهي", hs_culinary),
    "hs-tourism":  ("إدارة السياحة", hs_tourism),
    "hs-events":   ("إدارة الفعاليات والمؤتمرات والمعارض", hs_events),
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
