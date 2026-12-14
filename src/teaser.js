/* لقاءات القصيم 26 — TikTok teaser v3 (synced to the recorded voice-over)
 *  0.0– 4.0  photo · «لقاء يصنع الفرق»          VO: تدري إن لقاء واحد ممكن يغيّر مستقبلك المهني؟
 *  4.0– 6.6  chrome pin + Qassim landmarks · «وجهتنا القصيم»   VO: هالمرة، وجهتنا القصيم!
 *  6.6–12.6  chrome icons one after another · معرفة → تواصل → تطور مهني   VO: نتبادل المعرفة، نوسّع علاقاتنا، ونكتشف ممكنات تدعم طموحنا
 * 12.6–16.6  «كونوا على الموعد» + glowing date / time / place cards        VO: كونوا على الموعد مع لقاءات القصيم
 * 16.6–22.0  key visual «خطوات تبدأ بلقاء» → register QR
 * Brand colours only (white, #005688, #01AA6B, #DC7B2C); brand shapes keep moving in the background.
 */
(() => {
'use strict';
const Q = new URLSearchParams(location.search);
const FPS = 30, W = 1080, H = 1920;
const IMG = '../assets/img/', TZ = IMG + 'teaser/', CH = TZ + 'chrome/';
const S2 = 4.0, S3 = 6.6, S4 = 12.6, S5 = 16.6, QR_T = 18.4, DUR = 22;
const PIL = [6.95, 8.35, 9.95];                 // VO: المعرفة / علاقاتنا / طموحنا
const VO = { file: 'assets/audio/vo_teaser.mp3', segments: [[0.0, 3.62, 0.30], [3.80, 5.92, 4.40], [5.98, 11.52, 6.90], [11.62, 14.37, 12.90]] };

// ------------------------------------------------------------------ utils
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const P = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, x) => a + (b - a) * x;
const E = {
  o2: x => 1 - (1 - x) * (1 - x), o3: x => 1 - Math.pow(1 - x, 3), i2: x => x * x, i3: x => x * x * x,
  io3: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  back: x => { const c1 = 1.6, c3 = c1 + 1; return x <= 0 ? 0 : 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  bounce: x => { const n = 7.5625, d = 2.75;
    if (x < 1 / d) return n * x * x; if (x < 2 / d) return n * (x -= 1.5 / d) * x + 0.75;
    if (x < 2.5 / d) return n * (x -= 2.25 / d) * x + 0.9375; return n * (x -= 2.625 / d) * x + 0.984375; },
};
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const ic = n => `<span class="ic">${ICONS[n]}</span>`;
const mk = html => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const add = (parent, html) => { const e = mk(html); parent.appendChild(e); return e; };
const $$ = (sel, r = document) => [...r.querySelectorAll(sel)];
function T(e, o = {}) {
  const { x = 0, y = 0, s = 1, r = 0, ry = 0, rx = 0, o: op = 1, b = 0 } = o;
  const p3 = ry || rx ? ` perspective(1400px) rotateY(${ry.toFixed(2)}deg) rotateX(${rx.toFixed(2)}deg)` : '';
  e.style.transform = `translate(-50%,-50%) translate(${x.toFixed(2)}px,${y.toFixed(2)}px)${p3} rotate(${r.toFixed(2)}deg) scale(${s.toFixed(4)})`;
  e.style.opacity = op; e.style.filter = b > 0.15 ? `blur(${b.toFixed(2)}px)` : '';
  e.style.display = op <= 0.003 ? 'none' : '';
}
const place = (e, x, y) => { e.style.left = x + 'px'; e.style.top = y + 'px'; };
const CUES = []; const cue = (t, type, v = 1) => CUES.push({ t: +t.toFixed(3), type, v });

// ================================================================== BUILD
const root = document.getElementById('root');
const bgEl = add(root, `<div id="bg"></div>`); add(root, `<div id="bgshade"></div>`);

// moving brand shapes (Sadu cross / triangles) + light streaks + particles — campaign elements, always in motion
const SHAPE = {
  cross: c => `<svg viewBox="0 0 100 100"><path d="M34 4H66V34H96V66H66V96H34V66H4V34H34Z" fill="none" stroke="${c}" stroke-width="6" stroke-linejoin="round"/></svg>`,
  tri: c => `<svg viewBox="0 0 100 100"><path d="M50 10L92 84H8Z" fill="none" stroke="${c}" stroke-width="7" stroke-linejoin="round"/></svg>`,
  trif: c => `<svg viewBox="0 0 100 100"><path d="M50 10L92 84H8Z" fill="${c}"/></svg>`,
};
const shapes = [];
{ const r = rng(31);
  [[95, 330, 78, 'cross', '#ffffff'], [990, 300, 56, 'tri', '#ffffff'], [60, 820, 46, 'trif', '#DC7B2C'], [1020, 760, 70, 'cross', '#01AA6B'],
   [150, 1250, 52, 'tri', '#01AA6B'], [960, 1180, 44, 'trif', '#ffffff'], [80, 1560, 60, 'cross', '#DC7B2C'], [1010, 1530, 50, 'tri', '#DC7B2C'],
   [300, 230, 34, 'trif', '#01AA6B'], [770, 1640, 36, 'cross', '#ffffff'], [520, 1700, 30, 'trif', '#DC7B2C'], [720, 250, 30, 'tri', '#01AA6B']]
  .forEach(([x, y, sz, k, c], i) => { const e = add(root, `<div class="shape">${SHAPE[k](c)}</div>`);
    e.style.width = e.style.height = sz + 'px'; e.style.filter = `drop-shadow(0 0 6px ${c}) drop-shadow(0 0 16px ${c})`;
    place(e, x, y); shapes.push({ e, ph: r() * 6.28, sp: 0.5 + r() * 0.6, rs: (r() - 0.5) * 40, amp: 18 + r() * 22, dx: (r() - 0.5) * 40 }); }); }
const streaks = [[200, 380, 820], [880, 980, 560], [300, 1500, 700]].map(([x, y, w], i) => { const e = add(root, `<div class="streak"></div>`); e.style.width = w + 'px'; place(e, x, y); return { e, ph: i * 0.33 }; });
const ptcs = []; { const r = rng(77); for (let i = 0; i < 34; i++) { const c = ['#ffffff', '#01AA6B', '#DC7B2C'][i % 3], s = 4 + r() * 7;
  const e = add(root, `<div class="ptc" style="width:${s}px;height:${s}px;background:${c};box-shadow:0 0 10px ${c}"></div>`);
  ptcs.push({ e, x: 60 + r() * 960, y: r() * H, sp: 30 + r() * 60, ph: r() * 6.28 }); } }

// --- scene 1: photo + «لقاء يصنع الفرق»
const photoWrap = add(root, `<div style="position:absolute;inset:0;overflow:hidden"><div id="photo"></div><div id="photoshade"></div></div>`);
const photo = photoWrap.querySelector('#photo');
function HW(html, y, fs) { const e = add(root, `<div class="hw" style="top:${y}px;font-size:${fs}px;transform:translateY(-50%)">${html}</div>`); return { e, ws: $$('.w', e) }; }
const W1 = HW(`<span class="w">لقاء</span>`, 290, 150);
const W2 = HW(`<span class="w lt" style="font-size:.64em">يصنع</span> <span class="w box">الفرق</span>`, 535, 150);

// --- scene 2: chrome pin + landmarks + «وجهتنا القصيم»
const land = add(root, `<img class="a" src="${TZ}landmarks.png" style="width:1080px">`); place(land, 540, 1330);
function chrome(src, w) {
  const e = add(root, `<div class="obj" style="width:${w}px"><img src="${src}"><div class="shine"></div></div>`);
  const sh = e.querySelector('.shine'); sh.style.webkitMaskImage = sh.style.maskImage = `url(${src})`; return { e, sh };
}
const pin = chrome(CH + 'pin.png', 230); place(pin.e, 540, 470);
const W3 = HW(`<span class="w lt">وجهتنا</span>`, 770, 92);
const W4 = HW(`<span class="w">القصيم</span>`, 920, 176);

// --- scene 3: chrome icons, one after another
const halo = add(root, `<div class="halo"></div>`); halo.style.width = halo.style.height = '760px'; place(halo, 540, 820);
const ring = add(root, `<svg class="ring" viewBox="0 0 700 700" style="width:700px;height:700px"><circle cx="350" cy="350" r="330"/><circle class="b" cx="350" cy="350" r="300"/></svg>`); place(ring, 540, 820);
const PILLARS = [['knowledge', 'معرفة', 600], ['network', 'تواصل', 600], ['growth', 'تطور مهني', 520]].map(([f, label, w], i) => {
  const o = chrome(CH + f + '.png', w); place(o.e, 540, 820);
  const lb = add(root, `<div class="plabel" style="top:1300px;transform:translateY(-50%)">${label.split(' ').map(x => `<span class="w">${x}</span>`).join(' ')}</div>`);
  return { ...o, lb, ws: $$('.w', lb), a: PIL[i], b: i < 2 ? PIL[i + 1] - 0.05 : S4 - 0.1 };
});
const bursts = PIL.map((a, k) => { const r = rng(100 + k); return Array.from({ length: 14 }, (_, i) => {
  const c = ['#ffffff', '#01AA6B', '#DC7B2C'][i % 3]; const e = add(root, `<div class="ptc" style="width:14px;height:14px;background:${c};box-shadow:0 0 14px ${c}"></div>`);
  return { e, ang: (i / 14) * 6.283 + r() * 0.4, d: 280 + r() * 160, a }; }); });

// --- scene 4: «كونوا على الموعد» + glowing cards (content from the supplied overlay)
const W5 = HW(`<span class="w">كونوا</span>`, 415, 150);
const W6 = HW(`<span class="w lt" style="font-size:.64em">على</span> <span class="w box">الموعد</span>`, 655, 150);
const ICO = {
  pin: '<path pathLength="1" d="M24 44C24 44 10.5 29 10.5 18.5a13.5 13.5 0 0 1 27 0C37.5 29 24 44 24 44Z"/><circle pathLength="1" cx="24" cy="18.5" r="5.5"/>',
  clock: '<circle pathLength="1" cx="24" cy="24" r="19"/>' + Array.from({ length: 12 }, (_, k) => { const a = k * Math.PI / 6, c = Math.cos(a), s_ = Math.sin(a);
    return `<line pathLength="1" x1="${(24 + 15 * c).toFixed(2)}" y1="${(24 + 15 * s_).toFixed(2)}" x2="${(24 + 17.5 * c).toFixed(2)}" y2="${(24 + 17.5 * s_).toFixed(2)}"/>`; }).join('') +
    '<line pathLength="1" x1="24" y1="24" x2="15.5" y2="20"/><line pathLength="1" x1="24" y1="24" x2="32" y2="19"/>',
  cal: '<rect pathLength="1" x="7" y="9" width="34" height="33" rx="2.5"/><line pathLength="1" x1="16" y1="5" x2="16" y2="12"/><line pathLength="1" x1="32" y1="5" x2="32" y2="12"/>' +
    [[0, 4], [1, 4], [2, 3]].map(([row, n]) => Array.from({ length: n }, (_, k) => `<rect pathLength="1" x="${12.5 + k * 6.5}" y="${18 + row * 7}" width="4" height="4" rx=".6"/>`).join('')).join(''),
};
const CARDS = [['pin', 'مركز الملك خالد الحضاري'], ['clock', '09:00 ص - 03:00 م'], ['cal', '21&rlm;-&rlm;23 ديسمبر']]
  .map(([icon, a], i) => { const e = add(root, `<div class="icard v${i}"><div class="ico"><svg viewBox="0 0 48 48">${ICO[icon]}</svg></div><div class="tx">${a}</div><div class="sweep"></div></div>`);
    place(e, 540, 940 + i * 250); return { e, sw: e.querySelector('.sweep'), ico: e.querySelector('.ico'), strokes: [...e.querySelectorAll('.ico svg > *')], a: 13.2 + i * 0.32 }; });
const BOXES = $$('.hw .box');

// --- scene 5: key visual (soft-edged layers) → QR
const F = 1080 / 1125;
const hero = add(root, `<img class="a" src="${TZ}hero_feather.png" style="width:${1102 * F}px">`);
const tagline = add(root, `<img class="a" src="${IMG}end_tagline.png" style="width:${739 * F}px">`);
place(hero, 540 + (551 - 562.5) * F, (814 + 1760) / 2 * F); place(tagline, 540 + (561.5 - 562.5) * F, (361 + 740) / 2 * F);
const qr = add(root, `<div class="qrw"><div class="lbl">سجّل الآن</div><div class="qcard"><img src="${TZ}qr_card.png"></div></div>`); place(qr, 540, 905);
const qcard = qr.querySelector('.qcard');

// --- brand frame from the supplied overlay
const topLogo = add(root, `<img class="a" src="${TZ}logo.png" style="width:250px">`); place(topLogo, 925, 97.5);
const botLogos = add(root, `<img class="a" src="${TZ}logos_bottom.png" style="width:400px">`); place(botLogos, 850, 1820);
const social = add(root, `<img class="a" src="${TZ}social.png" style="width:240px">`); place(social, 150, 1857.5);
const flash = add(root, `<div id="flash"></div>`);

// ================================================================== RENDER
function words(k, t, a, b, { stagger = 0.12, pop = 1.6 } = {}) {
  const vis = t > a - 0.02 && t < b + 0.02; k.e.style.display = vis ? '' : 'none'; if (!vis) return;
  const u = E.io3(P(t, b - 0.3, b));
  k.ws.forEach((w, i) => { const p = P(t, a + i * stagger, a + i * stagger + 0.42);
    w.style.opacity = (E.o3(Math.min(1, p * 1.8)) * (1 - u)).toFixed(3);
    w.style.transform = `translateY(${((1 - E.o3(p)) * 40 - u * 50).toFixed(1)}px) scale(${(lerp(pop, 1, E.back(p)) * lerp(1, 1.15, u)).toFixed(3)})`;
    w.style.filter = p < 1 || u > 0 ? `blur(${((1 - E.o3(p)) * 14 + u * 10).toFixed(1)}px)` : ''; });
}
function chromeT(o, t, { x = 0, y = 0, s = 1, ry = 0, o: op = 1, b = 0, shineAt = -9 }) {
  T(o.e, { x, y, s, ry, o: op, b });
  const k = P(t, shineAt, shineAt + 0.9); o.sh.style.backgroundPosition = `${lerp(130, -30, E.io3(k)).toFixed(1)}% 0`; o.sh.style.opacity = k > 0 && k < 1 ? 1 : 0;
}

function render(t) {
  // background + always-moving brand elements
  bgEl.style.transform = `scale(${(1.05 + 0.03 * Math.sin(t * 0.35)).toFixed(4)}) rotate(${(Math.sin(t * 0.2) * 1.2).toFixed(2)}deg) translate(${(Math.sin(t * 0.3) * 16).toFixed(1)}px,${(Math.cos(t * 0.25) * 20).toFixed(1)}px)`;
  shapes.forEach((s, i) => { const k = E.o3(P(t, 0.2 + i * 0.05, 1.0 + i * 0.05));
    T(s.e, { x: Math.sin(t * s.sp * 0.7 + s.ph) * s.dx, y: Math.sin(t * s.sp + s.ph) * s.amp, r: t * s.rs + s.ph * 30, s: 1 + 0.12 * Math.sin(t * 1.3 + s.ph), o: 0.85 * k }); });
  streaks.forEach(s => { const k = ((t * 0.22 + s.ph) % 1); T(s.e, { x: lerp(-420, 420, k), y: lerp(300, -300, k), r: -52, o: 0.75 * Math.sin(Math.PI * k) }); });
  ptcs.forEach(p => { const y = ((p.y - t * p.sp) % H + H) % H; T(p.e, { x: p.x + Math.sin(t + p.ph) * 18, y, o: 0.35 + 0.35 * Math.sin(t * 2.3 + p.ph), s: 1 }); });
  // white flash on the scene cuts
  flash.style.opacity = Math.max(...[S2, S3, S4, S5].map(c => 0.45 * Math.exp(-Math.pow((t - c) / 0.09, 2)))).toFixed(3);

  // scene 1 — photo with push-in, then zoom-through
  { const k = P(t, 0, 3.6), z = E.i3(P(t, 3.55, S2 + 0.05));
    photo.style.transform = `scale(${(lerp(1.0, 1.12, E.o2(k)) + 0.55 * z).toFixed(4)}) rotate(${(-1.6 * k).toFixed(2)}deg) translateY(${(-18 * k).toFixed(1)}px)`;
    photoWrap.style.opacity = (E.o3(P(t, 0, 0.35)) * (1 - E.o3(P(t, S2 - 0.25, S2 + 0.05)))).toFixed(3);
    photoWrap.style.filter = z > 0.01 ? `blur(${(z * 16).toFixed(1)}px)` : ''; photoWrap.style.display = t > S2 + 0.1 ? 'none' : ''; }
  words(W1, t, 0.45, 3.85); words(W2, t, 0.85, 3.85, { stagger: 0.28 });
  { const punch = Math.exp(-Math.pow((t - 2.55) / 0.12, 2)); W2.e.style.transform = `translateY(-50%) scale(${(1 + 0.06 * punch).toFixed(3)})`; }

  // scene 2 — chrome pin drops, landmarks rise, «وجهتنا القصيم»
  { const out = E.io3(P(t, S3 - 0.35, S3 + 0.05)), dp = P(t, S2 + 0.4, S2 + 1.2);
    chromeT(pin, t, { y: (1 - E.bounce(dp)) * -620 + Math.sin(t * 2.2) * 10 * P(t, S2 + 1.2, S2 + 1.5) - 60 * out, s: lerp(1, 0.7, out),
      ry: Math.sin(t * 1.6) * 24 * P(t, S2 + 1.1, S2 + 1.6), o: (dp > 0 ? 1 : 0) * (1 - out), b: out * 10, shineAt: S2 + 1.3 });
    const lk = E.o3(P(t, S2 + 0.35, S2 + 1.3));
    T(land, { y: (1 - lk) * 260 + Math.sin(t * 0.9) * 8 + 80 * out, s: lerp(0.9, 1, lk) * (1 + 0.025 * (t - S2)), o: lk * (1 - out), b: out * 8 }); }
  words(W3, t, 5.28, S3 - 0.05); words(W4, t, 5.5, S3 - 0.05, { pop: 1.9 });

  // scene 3 — chrome icons one after another with halo + spinning ring
  { const k = E.o3(P(t, S3, S3 + 0.5)) * (1 - E.io3(P(t, S4 - 0.35, S4))); T(halo, { o: k, s: 1 + 0.06 * Math.sin(t * 3) });
    T(ring, { o: k, r: t * 40, s: lerp(0.7, 1, k) }); }
  PILLARS.forEach((p, i) => {
    const ip = P(t, p.a, p.a + 0.55), op = P(t, p.b - 0.28, p.b);
    const vis = t > p.a - 0.02 && t < p.b + 0.02;
    chromeT(p, t, { y: Math.sin(t * 2) * 12, s: lerp(0.25, 1, E.back(ip)) * lerp(1, 1.45, E.i2(op)), ry: lerp(80, 0, E.o3(ip)) + Math.sin(t * 1.7) * 14,
      o: vis ? E.o3(Math.min(1, ip * 2)) * (1 - E.o3(op)) : 0, b: (1 - E.o3(ip)) * 14 + op * 16, shineAt: p.a + 0.55 });
    words({ e: p.lb, ws: p.ws }, t, p.a + 0.12, p.b, { stagger: 0.1, pop: 1.8 });
  });
  bursts.forEach(bs => bs.forEach(d => { const k = P(t, d.a + 0.05, d.a + 0.85);
    T(d.e, { x: Math.cos(d.ang) * d.d * E.o3(k), y: Math.sin(d.ang) * d.d * E.o3(k), s: 1 - 0.6 * k, o: k > 0 && k < 1 ? 1 - E.i2(k) : 0 }); d.e.style.left = '540px'; d.e.style.top = '820px'; }));

  // scene 4 — «كونوا على الموعد» + glowing cards
  words(W5, t, 12.72, S5 - 0.05); words(W6, t, 12.9, S5 - 0.05, { stagger: 0.14 });
  BOXES.forEach((b, i) => { const g = 0.5 + 0.5 * Math.sin(t * 3.2 + i); b.style.boxShadow = `0 0 ${(24 + 34 * g).toFixed(0)}px rgba(255,255,255,${(0.3 + 0.3 * g).toFixed(2)}),0 14px 34px rgba(0,30,60,.25)`; });
  CARDS.forEach((c, i) => {
    const ip = P(t, c.a, c.a + 0.55), out = P(t, S5 - 0.35 + i * 0.05, S5 + i * 0.05);
    T(c.e, { x: (1 - E.o3(ip)) * 260 - E.i2(out) * 700, ry: lerp(-35, 0, E.o3(ip)) + Math.sin(t * 1.4 + i) * 3, s: lerp(0.85, 1, E.back(ip)), o: E.o3(Math.min(1, ip * 2)) * (1 - E.i2(out)), b: (1 - E.o3(ip)) * 10 });
    const glow = 0.5 + 0.5 * Math.sin(t * 3 + i * 1.2), land_ = Math.exp(-Math.pow((t - c.a - 0.5) / 0.18, 2));
    c.e.style.boxShadow = `0 0 ${(26 + 30 * glow + 60 * land_).toFixed(0)}px rgba(255,255,255,${(0.22 + 0.18 * glow + 0.4 * land_).toFixed(2)}),inset 0 0 30px rgba(255,255,255,.12)`;
    const sw = (t - c.a - 0.6) % 1.8; c.sw.style.backgroundPosition = `${lerp(140, -40, clamp(sw / 0.9)).toFixed(1)}% 0`;
    c.ico.style.transform = `scale(${(lerp(0.3, 1, E.back(P(t, c.a + 0.15, c.a + 0.6))) * (1 + 0.05 * glow)).toFixed(3)}) rotate(${(Math.sin(t * 2 + i) * 6).toFixed(1)}deg)`;
    c.strokes.forEach((el, k) => { el.style.strokeDashoffset = (1 - E.io3(P(t, c.a + 0.2 + k * 0.02, c.a + 0.85 + k * 0.02))).toFixed(3); });
  });

  // scene 5 — key visual in, then opens for the QR
  { const q = E.io3(P(t, QR_T, QR_T + 0.7)), vis = t > S5 - 0.05;
    const hk = E.o3(P(t, S5 + 0.05, S5 + 1.1)); T(hero, { o: vis ? hk : 0, y: (1 - hk) * 120 + q * 225 + Math.sin(t * 1.1) * 6, s: lerp(1.1, 1, hk) * lerp(1, 0.70, q) * (1 + 0.01 * Math.sin(t * 0.9)) });
    const tk = E.o3(P(t, S5 + 0.35, S5 + 1.15)); T(tagline, { o: vis ? tk : 0, y: (1 - tk) * 40 - q * 160, s: lerp(1.15, 1, tk) * lerp(1, 0.74, q), b: (1 - tk) * 14 });
    const qp = P(t, QR_T + 0.35, QR_T + 0.9), pulse = Math.max(0, Math.sin((t - QR_T - 1.0) * 3.4));
    T(qr, { o: E.o3(Math.min(1, qp * 2)), s: lerp(0.5, 1, E.back(qp)) * (1 + 0.025 * pulse), ry: lerp(40, 0, E.o3(qp)) });
    qcard.style.boxShadow = `0 0 0 ${(6 + 6 * pulse).toFixed(1)}px rgba(255,255,255,.28),0 0 ${(30 + 40 * pulse).toFixed(0)}px rgba(255,255,255,${(0.35 + 0.35 * pulse).toFixed(2)})`; }

  // brand frame (after the photo)
  { const k = E.o3(P(t, S2 + 0.1, S2 + 0.8)); T(topLogo, { o: k, y: (1 - k) * -24 }); T(botLogos, { o: k, y: (1 - k) * 24 }); T(social, { o: k, y: (1 - k) * 24 }); }
}

function buildCues() {
  cue(0.4, 'whoosh', 0.7); cue(0.85, 'pop', 0.7); cue(1.13, 'pop', 0.9);
  cue(S2 - 0.35, 'riser', 0.35); cue(S2, 'impact', 0.35); cue(S2 + 0.4, 'whoosh', 0.7); cue(S2 + 1.12, 'drop', 1.0); cue(5.5, 'pop', 0.8);
  cue(S3, 'swoosh', 0.7); PIL.forEach(a => { cue(a, 'whoosh', 0.9); cue(a + 0.25, 'sparkle', 0.55); });
  cue(S4, 'swoosh', 0.8); cue(12.72, 'pop', 0.8); cue(12.9, 'pop', 0.8); CARDS.forEach(c => cue(c.a + 0.2, 'check', 0.7));
  cue(S5 - 0.8, 'riser', 0.5); cue(S5, 'impact', 0.5); cue(S5 + 0.4, 'whoosh', 0.6);
  cue(QR_T, 'swoosh', 0.6); cue(QR_T + 0.45, 'success', 0.85);
}

window.COMP = { W, H, FPS, DUR, FMT: 'v', frames: Math.round(DUR * FPS), CUES, MARKS: { steps: [1.0, 4.0, 6.5, 9.5, 12.5], sum: 14.5, end: S5, dur: DUR, vo: VO } };
window.renderFrame = f => render(f / FPS);
window.renderTime = t => render(t);
window.compReady = (async () => {
  await document.fonts.load('700 20px "SST Arabic"'); await document.fonts.load('500 20px "SST Arabic"');
  await document.fonts.ready;
  await new Promise(r => { const im = new Image(); im.onload = im.onerror = r; im.src = IMG + 'people_v.jpg'; });
  await Promise.all([...document.images].map(im => im.complete ? 0 : new Promise(r => { im.onload = im.onerror = r; })));
  buildCues(); render(+Q.get('t') || 0);
  return true;
})();
})();
