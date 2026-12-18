/* لقاءات القصيم 26 — «تبقى 02 يومان · للطموح لقاء ينتظر»  (1080x1920, no logos)
 * Motion version of the supplied 4:5 post. Loops seamlessly (GIF): the background moves on a period of DUR,
 * the neon shapes and text build in, breathe, then ease out back to the bare background.
 * URL params: t=<seconds> still · ref=1 overlays the source design at 50% for alignment · gif=1 keeps the background still.
 */
(() => {
'use strict';
const Q = new URLSearchParams(location.search);
const FPS = 30, W = 1080, H = 1920, DUR = 7;
const OM = 2 * Math.PI / DUR;                    // all ambient motion is periodic over DUR → seamless loop
const OUT0 = 6.15, OUT1 = 6.85;
const GIF = !!Q.get('gif');                  // ease-out of the foreground

// ------------------------------------------------------------------ utils
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const P = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, x) => a + (b - a) * x;
const E = {
  o2: x => 1 - (1 - x) * (1 - x), o3: x => 1 - Math.pow(1 - x, 3), o5: x => 1 - Math.pow(1 - x, 5),
  i2: x => x * x, io3: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  io2: x => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2),
  back: x => { const c1 = 1.4, c3 = c1 + 1; return x <= 0 ? 0 : 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
};
const mk = html => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const add = (parent, html) => { const e = mk(html); parent.appendChild(e); return e; };
function T(e, o = {}) {
  const { x = 0, y = 0, s = 1, r = 0, o: op = 1, b = 0, f = '' } = o;
  e.style.transform = `translate(-50%,-50%) translate(${x.toFixed(2)}px,${y.toFixed(2)}px) rotate(${r.toFixed(2)}deg) scale(${s.toFixed(4)})`;
  e.style.opacity = op;
  e.style.filter = (f + (b > 0.15 ? ` blur(${b.toFixed(2)}px)` : '')).trim();
  e.style.display = op <= 0.003 ? 'none' : '';
}
const place = (e, x, y) => { e.style.left = x + 'px'; e.style.top = y + 'px'; };
const CUES = []; const cue = (t, type, v = 1) => CUES.push({ t: +t.toFixed(3), type, v });
// neon "switch-on" flicker
const flick = (t, a) => t < a ? 0 : t < a + 0.05 ? 0.9 : t < a + 0.09 ? 0.25 : t < a + 0.15 ? 1 : t < a + 0.19 ? 0.55 : 1;

// design (1600x2000) → frame mapping: the text block x 280–1320 lands on 130–952
const K = 0.79, DX = -91.2, DY = 176.6;
const X = x => x * K + DX, Y = y => y * K + DY;
const pts = a => a.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(' ');

// ================================================================== BUILD
const root = document.getElementById('root');
const bg = add(root, `<div id="bg"></div>`);

// light streaks (top-left, like the design), sliding slowly along their direction
const STREAKS = [[-60, 260, 900, 0.0, 0.9], [120, 40, 1100, 0.35, 1], [380, -40, 820, 0.62, 0.7], [-120, 700, 700, 0.18, 0.55]]
  .map(([x, y, w, ph, a]) => { const e = add(root, `<div class="streak"></div>`); e.style.width = w + 'px'; place(e, x, y); return { e, ph, a }; });

// faint background shapes (always present, drifting)
const ghost = (svg, x, y, w, ph) => { const e = add(root, `<div class="ghost a" style="width:${w}px;height:${w}px">${svg}</div>`); place(e, x, y); return { e, ph }; };
const CROSS_D = 'M34 4H66V34H96V66H66V96H34V66H4V34H34Z';
const GHOSTS = [
  ghost(`<svg viewBox="0 0 100 100"><path d="${CROSS_D}" fill="rgba(0,50,70,.08)" stroke="rgba(0,45,70,.22)" stroke-width="2.5"/></svg>`, X(610), Y(770), 150, 0.4),
  ghost(`<svg viewBox="0 0 100 100"><path d="${CROSS_D}" fill="rgba(160,70,20,.16)" stroke="rgba(150,60,10,.18)" stroke-width="2"/></svg>`, X(185), Y(1185), 110, 2.1),
  ghost(`<svg viewBox="0 0 100 100"><path d="M10 50L88 12V88Z" fill="none" stroke="rgba(0,60,90,.35)" stroke-width="3"/></svg>`, X(228), Y(628), 64, 1.2),
  ghost(`<svg viewBox="0 0 100 100"><path d="M50 8L92 84H8Z" fill="rgba(0,50,70,.22)"/></svg>`, X(510), Y(610), 40, 3.0),
  ghost(`<svg viewBox="0 0 100 100"><path d="M8 20L92 50L8 80Z" fill="rgba(0,60,70,.18)"/></svg>`, X(760), Y(968), 70, 4.2),
  ghost(`<svg viewBox="0 0 100 100"><path d="${CROSS_D}" fill="none" stroke="rgba(255,255,255,.10)" stroke-width="2.5"/></svg>`, 930, 1640, 96, 5.0),
  ghost(`<svg viewBox="0 0 100 100"><path d="M50 8L92 84H8Z" fill="none" stroke="rgba(255,255,255,.14)" stroke-width="3"/></svg>`, 170, 300, 56, 0.9),
];

// neon stepped cross (traced from the design), drawn with an outer glow line + inner white core
const CROSS_PTS = [[490, 703], [490, 782.5], [572.5, 780], [567.5, 865], [652.5, 862.5], [650, 970], [570, 970], [567.5, 1047.5], [462.5, 1047.5],
  [467.5, 960], [382.5, 962.5], [387.5, 880], [302.5, 882.5], [305, 775], [387.5, 777.5], [387.5, 703]];
const cross = add(root, `<svg class="cross a" style="left:0;top:0;width:${W}px;height:${H}px;transform:none" viewBox="0 0 ${W} ${H}">
  <polygon points="${pts(CROSS_PTS)}" fill="rgba(40,230,230,.05)" stroke="none"/>
  <polyline class="cg" points="${pts(CROSS_PTS)}" fill="none" stroke="#21E3E0" stroke-width="7" stroke-linejoin="miter" pathLength="1" stroke-dasharray="1 1"/>
  <polyline class="cc" points="${pts(CROSS_PTS)}" fill="none" stroke="#E9FFFF" stroke-width="2" stroke-linejoin="miter" pathLength="1" stroke-dasharray="1 1"/>
</svg>`);
const crossG = cross.querySelector('.cg'), crossC = cross.querySelector('.cc'), crossFill = cross.querySelector('polygon');

// thin wire triangle behind «02»
const wire = add(root, `<svg class="wire a" style="left:0;top:0;width:${W}px;height:${H}px;transform:none" viewBox="0 0 ${W} ${H}">
  <polygon points="${pts([[930, 1225], [1200, 1095], [1165, 1365]])}" fill="none" stroke="#3CF2D0" stroke-width="2" pathLength="1" stroke-dasharray="1 1"/></svg>`);
const wireP = wire.querySelector('polygon');

// three neon triangles (green / blue / orange)
const TRI = [
  { c: '#3BF0A8', v: [[968, 462], [1040, 482], [992, 535]], a: 0.55 },
  { c: '#22B8F5', v: [[1058, 478], [1128, 463], [1108, 533]], a: 0.72, fill: 'rgba(0,40,80,.55)' },
  { c: '#FF8A2A', v: [[1098, 548], [1128, 620], [1055, 608]], a: 0.89 },
].map(tr => {
  const cx = tr.v.reduce((s, p) => s + p[0], 0) / 3, cy = tr.v.reduce((s, p) => s + p[1], 0) / 3;
  const loc = tr.v.map(([x, y]) => [(x - cx) * K + 60, (y - cy) * K + 60]);
  const pl = loc.map(p => p.join(',')).join(' ');
  const e = add(root, `<div class="neon a" style="width:120px;height:120px"><svg viewBox="0 0 120 120">
    <polygon points="${pl}" fill="${tr.fill || 'none'}" stroke="${tr.c}" stroke-width="7" stroke-linejoin="round"/>
    <polygon points="${pl}" fill="none" stroke="rgba(255,255,255,.85)" stroke-width="1.6" stroke-linejoin="round"/></svg></div>`);
  place(e, X(cx), Y(cy));
  return { ...tr, e, ph: tr.a * 7 };
});

// texts (fitted to the design widths after the font loads)
const KASH = 'ـ';
const t1 = add(root, `<div class="txt t1"></div>`);
const t2 = add(root, `<div class="txt t2"><span class="d d0">0</span><span class="d roll"><span class="ghost2" style="visibility:hidden">2</span><span class="strip">${['7', '6', '5', '4', '3', '2'].map(d => `<span>${d}</span>`).join('')}</span></span></div>`);
const t3 = add(root, `<div class="txt t3">يومان</div>`);
const t4 = add(root, `<div class="txt t4"><span class="w">للطموح</span> <span class="w">لقاء</span> <span class="w">ينتظر</span></div>`);
const d0 = t2.querySelector('.d0'), roll = t2.querySelector('.roll'), strip = t2.querySelector('.strip');
const words = [...t4.querySelectorAll('.w')];

if (Q.get('ref')) { const r = add(root, `<img id="ref" src="../assets/src/countdown_ref.webp">`); r.style.width = 1600 * K + 'px'; place(r, DX, DY); }

// ---------- layout: glyph boxes measured on a canvas so the ink (not the line box) lands on the design positions
const cv = document.createElement('canvas').getContext('2d');
function ink(text, weight, fs) {
  cv.font = `${weight} ${fs}px "SST Arabic"`; cv.direction = 'rtl';
  const m = cv.measureText(text);
  return { w: m.actualBoundingBoxLeft + m.actualBoundingBoxRight, asc: m.actualBoundingBoxAscent, desc: m.actualBoundingBoxDescent, adv: m.width };
}
// place an element so that its ink box has its right edge at xr and its top at yt (font ascent from the line box top = fontBoundingBoxAscent)
function setText(el, text, weight, fs, xr, yt) {
  el.style.fontSize = fs + 'px';
  cv.font = `${weight} ${fs}px "SST Arabic"`;
  const m = cv.measureText(text);
  const lineTopToBase = (fs - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent; // line-height:1
  el.style.left = (xr - el.getBoundingClientRect().width) + 'px';
  el.style.top = (yt - (lineTopToBase - m.actualBoundingBoxAscent)) + 'px';
  return m;
}
function layout() {
  // «تبـــقـــــى»: kashida lengths follow the design (≈185px and ≈625px of line between the letters)
  const F1 = 132;
  const kw = ink(KASH, 700, F1).adv;
  const n1 = Math.max(1, Math.round((185 * K) / kw)), n2 = Math.max(1, Math.round((625 * K) / kw));
  const s1 = 'تب' + KASH.repeat(n1) + 'ق' + KASH.repeat(n2) + 'ى';
  t1.textContent = s1;
  setText(t1, s1, 700, F1, X(1320), Y(615));
  // «02»
  const F2 = 372; t2.style.fontSize = F2 + 'px';
  const m2 = ink('02', 700, F2);
  setText(t2, '02', 700, F2, X(1316), Y(822));
  // the roll window extends PAD above/below the line box and fades out there, so digits glide in softly
  const lh = t2.getBoundingClientRect().height, PAD = 110;
  cv.font = `700 ${F2}px "SST Arabic"`; const mm = cv.measureText('2');
  const base = (F2 - (mm.fontBoundingBoxAscent + mm.fontBoundingBoxDescent)) / 2 + mm.fontBoundingBoxAscent;
  const it = PAD + base - mm.actualBoundingBoxAscent, ib = PAD + base + mm.actualBoundingBoxDescent;
  const PX = 70;  // horizontal room so the motion-blurred digits are not cut at the window sides
  Object.assign(roll.style, { height: lh + 2 * PAD + 'px', margin: `${-PAD}px ${-PX}px`, padding: `${PAD}px ${PX}px` });
  strip.style.left = PX + 'px';
  roll.style.webkitMaskImage = roll.style.maskImage =
    `linear-gradient(180deg,transparent ${(it - 46).toFixed(0)}px,#000 ${(it - 4).toFixed(0)}px,#000 ${(ib + 4).toFixed(0)}px,transparent ${(ib + 70).toFixed(0)}px)`;
  strip.style.top = PAD + 'px'; roll.dataset.lh = lh;
  [...strip.children].forEach(s => { s.style.display = 'block'; s.style.height = lh + 'px'; });
  // «يومان» (light)
  setText(t3, 'يومان', 400, 152, X(690), Y(1022));
  // «للطموح لقاء ينتظر» — fitted to the block width
  let F4 = 120; t4.style.fontSize = F4 + 'px';
  const target = X(1316) - X(280);
  for (let i = 0; i < 4; i++) { F4 *= target / t4.getBoundingClientRect().width; t4.style.fontSize = F4 + 'px'; }
  setText(t4, 'للطموح لقاء ينتظر', 700, F4, X(1316), Y(1322));
  [t1, t2, t3, t4].forEach(e => { e.dataset.cx = parseFloat(e.style.left) + e.getBoundingClientRect().width / 2; e.dataset.cy = parseFloat(e.style.top) + e.getBoundingClientRect().height / 2; });
}

// ================================================================== RENDER
function render(t) {
  const out = E.io3(P(t, OUT0, OUT1));                      // foreground ease-out (→ loop start)
  const fo = 1 - out, fy = -26 * out, fb = 8 * out;

  // background: slow periodic drift
  if (GIF) bg.style.transform = 'scale(1.03)';            // GIF: still background → only the moving parts are re-encoded (much lighter file)
  else bg.style.transform = `translate(${(Math.sin(OM * t) * 22).toFixed(2)}px,${(Math.cos(OM * t) * 16).toFixed(2)}px) scale(${(1.03 + 0.012 * Math.sin(OM * t + 1)).toFixed(4)})`;
  STREAKS.forEach(s => {
    const k = ((t / DUR) + s.ph) % 1;                        // one pass per loop
    const d = lerp(-260, 420, k);
    s.e.style.transform = `rotate(52deg) translateX(${d.toFixed(1)}px)`;
    s.e.style.opacity = (s.a * Math.pow(Math.sin(Math.PI * k), 1.4)).toFixed(3);
  });
  GHOSTS.forEach((g, i) => T(g.e, { y: Math.sin(OM * t + g.ph) * 10, r: Math.sin(OM * t + g.ph * 1.3) * 5, o: 1 }));

  // neon triangles: switch on with a flicker, then float
  TRI.forEach((tr, i) => {
    const k = E.back(P(t, tr.a, tr.a + 0.55));
    const glow = 0.75 + 0.25 * Math.sin(OM * 2 * t + tr.ph);
    T(tr.e, { x: Math.sin(OM * t + tr.ph) * 5, y: Math.sin(OM * 2 * t + tr.ph) * 7 + fy, r: lerp(-35, 0, E.o3(P(t, tr.a, tr.a + 0.6))) + Math.sin(OM * t + tr.ph) * 6,
      s: lerp(0.4, 1, k), o: flick(t, tr.a) * fo, b: fb,
      f: `drop-shadow(0 0 ${(6 * glow).toFixed(1)}px ${tr.c}) drop-shadow(0 0 ${(16 * glow).toFixed(1)}px ${tr.c})` });
  });

  // neon cross: line draws itself, switches on, then breathes
  { const dk = E.io2(P(t, 0.95, 2.05));
    crossG.style.strokeDashoffset = (1 - dk).toFixed(4); crossC.style.strokeDashoffset = (1 - dk).toFixed(4);
    const on = t > 2.05 ? flick(t, 2.05) : 0.75, br = 0.8 + 0.2 * Math.sin(OM * 2 * t + 0.5);
    const g = (t > 0.95 ? 1 : 0) * on * br;
    cross.style.opacity = (fo * (t > 0.95 ? 1 : 0)).toFixed(3);
    cross.style.filter = `drop-shadow(0 0 ${(5 + 5 * g).toFixed(1)}px rgba(33,227,224,${(0.55 + 0.4 * g).toFixed(2)})) drop-shadow(0 0 ${(14 + 16 * g).toFixed(1)}px rgba(33,227,224,${(0.3 + 0.35 * g).toFixed(2)}))` + (fb > 0.15 ? ` blur(${fb.toFixed(1)}px)` : '');
    cross.style.transform = `translate(${(Math.sin(OM * t + 2) * 4).toFixed(2)}px,${(Math.sin(OM * 2 * t + 2) * 5 + fy).toFixed(2)}px)`;
    crossFill.style.opacity = E.o2(P(t, 1.9, 2.6)).toFixed(3); }

  // thin wire triangle
  { const k = E.io2(P(t, 2.1, 3.0)); wireP.style.strokeDashoffset = (1 - k).toFixed(4);
    wire.style.opacity = (0.75 * fo * (t > 2.1 ? 1 : 0)).toFixed(3);
    wire.style.filter = 'drop-shadow(0 0 6px rgba(60,242,208,.7))';
    wire.style.transform = `translate(${(Math.sin(OM * t + 4) * 6).toFixed(2)}px,${(Math.cos(OM * t + 4) * 6 + fy).toFixed(2)}px)`; }

  // «تبـــقـــى» writes right → left (kashida grows)
  { const k = E.io3(P(t, 0.15, 1.05));
    t1.style.clipPath = `inset(-30% 0 -30% ${((1 - k) * 100).toFixed(2)}%)`;
    t1.style.opacity = (E.o2(P(t, 0.15, 0.35)) * fo).toFixed(3);
    t1.style.transform = `translateY(${fy.toFixed(1)}px)`; t1.style.filter = fb > 0.15 ? `blur(${fb.toFixed(1)}px)` : ''; }

  // «02»: the 0 settles in, the 2 rolls down from 7 (countdown) and lands
  { const k0 = P(t, 0.8, 1.4);
    d0.style.opacity = E.o3(k0).toFixed(3);
    d0.style.transform = `translateY(${((1 - E.o3(k0)) * 60).toFixed(1)}px) scale(${lerp(1.12, 1, E.o3(k0)).toFixed(4)})`;
    d0.style.filter = k0 < 1 ? `blur(${((1 - E.o3(k0)) * 14).toFixed(1)}px)` : '';
    const kr = P(t, 0.95, 1.95), e = E.o5(kr), n = strip.children.length - 1;
    const lh = +roll.dataset.lh || 1;
    strip.style.transform = `translateY(${(-e * n * lh).toFixed(2)}px)`;
    const speed = kr > 0 && kr < 1 ? 5 * Math.pow(1 - kr, 4) : 0;
    strip.style.filter = speed > 0.05 ? `blur(${Math.min(16, speed * 7).toFixed(1)}px)` : '';
    roll.style.opacity = E.o2(P(t, 0.95, 1.15)).toFixed(3);
    const land = Math.exp(-Math.pow((t - 1.75) / 0.25, 2));
    const glow = 0.5 + 0.5 * Math.sin(OM * 2 * t - 1.2);
    // glow as a filter on the whole number (a text-shadow would be clipped by the roll window into a box)
    t2.style.textShadow = 'none';
    t2.style.opacity = fo.toFixed(3);
    t2.style.transform = `translateY(${fy.toFixed(1)}px) scale(${(1 + 0.012 * Math.sin(OM * 2 * t - 1.2)).toFixed(4)})`;
    t2.style.transformOrigin = '50% 50%';
    t2.style.filter = `drop-shadow(0 0 ${(10 + 14 * glow + 22 * land).toFixed(1)}px rgba(255,255,255,${(0.22 + 0.16 * glow + 0.4 * land).toFixed(2)})) drop-shadow(0 8px 22px rgba(0,35,60,.18))` + (fb > 0.15 ? ` blur(${fb.toFixed(1)}px)` : ''); }

  // «يومان» slides in from the left (light weight)
  { const k = E.o3(P(t, 1.45, 2.15));
    t3.style.opacity = (k * fo).toFixed(3);
    t3.style.transform = `translate(${((1 - k) * -60).toFixed(1)}px,${fy.toFixed(1)}px)`;
    const b = (1 - k) * 10 + fb; t3.style.filter = `url(#thin)` + (b > 0.15 ? ` blur(${b.toFixed(1)}px)` : ''); }

  // «للطموح لقاء ينتظر» word by word (right → left)
  words.forEach((w, i) => { const k = P(t, 1.9 + i * 0.16, 2.55 + i * 0.16);
    w.style.opacity = (E.o3(k) * fo).toFixed(3);
    w.style.transform = `translateY(${((1 - E.o3(k)) * 44 + fy).toFixed(1)}px)`;
    const b = (1 - E.o3(k)) * 12 + fb; w.style.filter = b > 0.15 ? `blur(${b.toFixed(1)}px)` : ''; });
}

// ---------- sound cues (used only if rendered with audio)
function buildCues() {
  cue(0.15, 'swoosh', 0.6); TRI.forEach(tr => cue(tr.a, 'blip', 0.5)); cue(0.95, 'whoosh', 0.6); cue(1.75, 'impact', 0.5);
  cue(2.05, 'sparkle', 0.6); [0, 1, 2].forEach(i => cue(1.9 + i * 0.16, 'tap', 0.4)); cue(OUT0, 'whoosh', 0.4);
}

// ---------- public API
window.COMP = { W, H, FPS, DUR, frames: Math.round(DUR * FPS), CUES, MARKS: { steps: [1, 2, 3, 4, 5], sum: 5.5, end: 6, dur: DUR } };
window.renderFrame = f => render(f / FPS);
window.renderTime = t => render(t);
window.compReady = (async () => {
  await document.fonts.load('700 40px "SST Arabic"'); await document.fonts.load('400 40px "SST Arabic"'); await document.fonts.ready;
  await Promise.all([...document.images].map(im => im.complete ? 0 : new Promise(r => { im.onload = im.onerror = r; })));
  layout(); buildCues(); render(+Q.get('t') || 0);
  return true;
})();
})();
