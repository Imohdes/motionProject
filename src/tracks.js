/* لقاءات القصيم 26 — "تعرّف على أبرز المسارات"  (intro + tracks + call to action, music only, kinetic text)
 * Deterministic: window.renderFrame(f) paints frame f. 1080x1920.
 */
(() => {
'use strict';
const Q = new URLSearchParams(location.search);
const FPS = 30, W = 1080, H = 1920;
const IMG = '../assets/img/';

// ------------------------------------------------------------------ timeline (120 BPM grid)
const T_INFO = 4.5, T_TR = 8.0, T_HOW = 17.5, END = 20.5, DUR = 25.5;
const ITEM0 = 9.0, ITEM_GAP = 1.45;

// ------------------------------------------------------------------ utils
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const P = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, x) => a + (b - a) * x;
const E = {
  o2: x => 1 - (1 - x) * (1 - x), o3: x => 1 - Math.pow(1 - x, 3), o5: x => 1 - Math.pow(1 - x, 5),
  i2: x => x * x, i3: x => x * x * x, io3: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  back: x => { const c1 = 1.5, c3 = c1 + 1; return x <= 0 ? 0 : 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
};
const ic = n => `<span class="ic">${ICONS[n]}</span>`;
const mk = html => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const add = (parent, html) => { const e = mk(html); parent.appendChild(e); return e; };
const $$ = (sel, r = document) => [...r.querySelectorAll(sel)];
function T(e, o = {}) {
  const { x = 0, y = 0, s = 1, r = 0, o: op = 1, b = 0 } = o;
  e.style.transform = `translate(-50%,-50%) translate(${x.toFixed(2)}px,${y.toFixed(2)}px) rotate(${r}deg) scale(${s})`;
  e.style.opacity = op; e.style.filter = b > 0.15 ? `blur(${b.toFixed(2)}px)` : '';
  e.style.display = op <= 0.003 ? 'none' : '';
}
const place = (e, x, y) => { e.style.left = x + 'px'; e.style.top = y + 'px'; };
// in/out envelope
function io(t, a, b, din = 0.45, dout = 0.35) { const i = E.o3(P(t, a, a + din)), u = E.io3(P(t, b - dout, b)); return { i, u, o: i * (1 - u) }; }
const CUES = []; const cue = (t, type, v = 1) => CUES.push({ t: +t.toFixed(3), type, v });

// ================================================================== BUILD
const root = document.getElementById('root');
add(root, `<div id="bg"></div>`); add(root, `<div id="bgshade"></div>`);
const bgEl = root.querySelector('#bg');

// line-art Qassim landmarks (castle, mud tower, Buraydah water tower, palms)
const la = add(root, `<svg id="lineart" viewBox="0 0 1080 460"></svg>`);
{
  const paths = [];
  paths.push('M40 440 H1040');                                                   // ground
  // castle walls + crenellations + towers + gate
  paths.push('M120 440 V330 H470 V440');
  let cren = 'M120 330'; for (let x = 120; x < 470; x += 22) cren += ` L${x + 11} 316 L${x + 22} 330`; paths.push(cren);
  paths.push('M140 440 V250 H205 V440'); paths.push('M140 250 L150 236 L160 250 L172 236 L184 250 L194 236 L205 250');
  paths.push('M395 440 V270 H455 V440'); paths.push('M395 270 L405 256 L415 270 L425 256 L435 270 L445 256 L455 270');
  paths.push('M270 440 V392 A25 25 0 0 1 320 392 V440');
  for (const x of [230, 350]) paths.push(`M${x} 380 L${x + 9} 366 L${x + 18} 380 V396 H${x} Z`);
  // tapered mud tower
  paths.push('M560 440 L586 150 L616 150 L642 440'); paths.push('M586 150 L601 118 L616 150');
  for (const y of [230, 300, 370]) paths.push(`M596 ${y} V${y + 22} M606 ${y} V${y + 22}`);
  // water tower: sphere + band + stem
  paths.push('M790 440 L808 208 M854 440 L836 208'); paths.push('M772 440 H872');
  paths.push('M822 140 m-74 0 a74 74 0 1 0 148 0 a74 74 0 1 0 -148 0');
  paths.push('M750 152 Q822 172 894 152');
  // palms
  for (const [x, h, f] of [[500, 120, 1], [960, 150, -1], [1010, 105, 1]]) {
    const top = 440 - h; paths.push(`M${x} 440 Q${x + 6 * f} ${440 - h / 2} ${x + 14 * f} ${top}`);
    const cx = x + 14 * f, cy = top;
    for (const [dx, dy] of [[-46, 14], [-34, -10], [0, -22], [34, -10], [46, 14]]) paths.push(`M${cx} ${cy} Q${cx + dx * 0.6} ${cy + dy - 14} ${cx + dx} ${cy + dy}`);
  }
  la.innerHTML = paths.map(d => `<path d="${d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>`).join('');
}
const laPaths = $$('path', la);

// photo intro
const photoWrap = add(root, `<div style="position:absolute;inset:0"><div id="photo"></div><div id="photoshade"></div></div>`);
const photo = photoWrap.querySelector('#photo');

// kinetic text helper: words animate in one by one
function KT(words, cls, y) {
  const e = add(root, `<div class="kt ${cls}">${words.map(([w, c]) => `<span class="w${c ? ' ' + c : ''}">${w}</span>`).join(' ')}</div>`);
  e.style.top = y + 'px'; e.style.transform = 'translateY(-50%)';
  return { e, ws: $$('.w', e) };
}
function animKT(k, t, a, b, stagger = 0.09) {
  const vis = t > a - 0.01 && t < b + 0.01; k.e.style.display = vis ? '' : 'none'; if (!vis) return;
  const u = E.io3(P(t, b - 0.3, b));
  k.ws.forEach((w, i) => { const p = E.o3(P(t, a + i * stagger, a + i * stagger + 0.45));
    w.style.opacity = p * (1 - u); w.style.transform = `translateY(${((1 - p) * 46 - u * 30).toFixed(1)}px)`;
    w.style.filter = p < 1 || u > 0 ? `blur(${((1 - p) * 10 + u * 6).toFixed(1)}px)` : ''; });
}
// scene 1 — photo
const K1 = KT([['خطوتك'], ['الجاية']], 'mid', 380);
const K2 = KT([['تبدأ'], ['بلقاء', 'hl']], 'big', 490);
const K3 = [KT([['فرص'], ['وظيفية']], 'mid', 340), KT([['تدريب'], ['وتأهيل']], 'mid', 445), KT([['ريادة'], ['أعمال']], 'mid', 550)];

// scene 2 — event info
const logo = add(root, `<img class="a" src="${IMG}logo_event_dark.png" style="width:400px">`); place(logo, 540, 560);
const K4 = KT([['لقاء'], ['يختصر'], ['خطوات..', 'hl']], 'small', 770);
const rows = [
  add(root, `<div class="irow a"><div class="ibox">${ic('calendar-days')}</div><div class="tx">20 – 23 ديسمبر 2026<small>أربعة أيام من الفرص</small></div></div>`),
  add(root, `<div class="irow a"><div class="ibox">${ic('map-pin')}</div><div class="tx">مركز الملك خالد الحضاري<small>بريدة</small></div></div>`),
];
place(rows[0], 540, 960); place(rows[1], 540, 1120);

// scene 3 — tracks (after the campaign poster: centre line, numbers and names alternate sides)
const TRACKS = [
  ['user-search', 'مسار الباحثين عن العمل'],
  ['building-2', 'مسار موظفيّ وموظفات القطاع الخاص'],
  ['graduation-cap', 'مسار الطلاب والطالبات'],
  ['handshake', 'مسار أصحاب العمل'],
  ['rocket', 'مسار ريادة الأعمال'],
];
const K5 = KT([['تعرّف'], ['على']], 'small', 300);
const K6 = KT([['أبرز'], ['المسارات', 'hl']], 'big', 395);
const tline = add(root, `<div id="tline"></div>`); tline.style.top = '535px'; tline.style.height = '960px';
const items = TRACKS.map(([icon, name], i) => {
  const y = 625 + i * 196, nameLeft = i % 2 === 0;
  const dot = add(root, `<div class="tdot a"></div>`); place(dot, 540, y);
  const num = add(root, `<div class="tnum a">${String(i + 1).padStart(2, '0')}</div>`); place(num, nameLeft ? 668 : 412, y);
  const box = add(root, `<div class="ibox sm a">${ic(icon)}</div>`); place(box, nameLeft ? 456 : 624, y);
  const nm = add(root, `<div class="a" style="width:236px;text-align:right;font-size:34px;font-weight:700;line-height:1.25">${name.split(' ').map(w => `<span class="w" style="display:inline-block">${w}</span>`).join(' ')}</div>`);
  place(nm, nameLeft ? 280 : 790, y);
  return { dot, num, box, nm, ws: $$('.w', nm), a: ITEM0 + i * ITEM_GAP, nameLeft };
});

// scene 4 — how to register
const how = add(root, `<div class="ibox a" style="width:170px;height:170px;border-radius:36px">${ic('scan-qr-code')}</div>`);
how.querySelector('.ic').style.width = how.querySelector('.ic').style.height = '86px'; place(how, 540, 640);
const K7 = KT([['سجّل'], ['في'], ['جدارات', 'hl']], 'big', 860);
const K8 = KT([['واحتفظ'], ['برمز'], ['دخولك'], ['على'], ['جوالك']], 'small', 975);
const chip = add(root, `<div class="chip a">${ic('file-x-2')}بدون سيرة ذاتية ورقية</div>`); place(chip, 540, 1100);

// scene 5 — call to action inside a line-drawn frame
const tagline = add(root, `<img id="tagline" class="a" src="${IMG}tagline.png">`); place(tagline, 540, 470);
const FR = { x: 200, y: 1000, w: 680, h: 330 };
const frame = add(root, `<svg id="frame" viewBox="0 0 1080 1920"><rect x="${FR.x}" y="${FR.y}" width="${FR.w}" height="${FR.h}" rx="28" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>`);
const frameRect = frame.querySelector('rect');
const corners = [['calendar-days', FR.x + FR.w, FR.y], ['map-pin', FR.x, FR.y], ['briefcase', FR.x + FR.w, FR.y + FR.h], ['graduation-cap', FR.x, FR.y + FR.h]]
  .map(([n, x, y]) => { const e = add(root, `<div class="ibox sm a" style="background:#0A5B86">${ic(n)}</div>`); place(e, x, y); return e; });
const cta = add(root, `<div id="cta" class="a">سجّل الآن</div>`); place(cta, 540, FR.y + FR.h / 2);
const ctasub = add(root, `<div id="ctasub" class="a">20 – 23 ديسمبر 2026 • بريدة</div>`); place(ctasub, 540, FR.y + FR.h + 95);

// ================================================================== RENDER
function render(t) {
  // background drift + line art drawing
  bgEl.style.transform = `scale(${(1.03 + 0.02 * Math.sin(t * 0.2)).toFixed(4)}) translate(${(Math.sin(t * 0.15) * 10).toFixed(1)}px,${(Math.cos(t * 0.12) * 12).toFixed(1)}px)`;
  laPaths.forEach((p, i) => { const a = T_INFO + 0.1 + (i / laPaths.length) * 1.2; p.style.strokeDashoffset = (1 - E.io3(P(t, a, a + 0.7))).toFixed(4); });

  // photo scene + transition
  { const k = P(t, 0, T_INFO + 0.4); const out = E.io3(P(t, T_INFO - 0.3, T_INFO + 0.4));
    photo.style.transform = `scale(${(lerp(1.0, 1.12, E.o2(k)) + 0.1 * out).toFixed(4)}) translateY(${(-24 * k).toFixed(1)}px)`;
    photoWrap.style.opacity = (E.o3(P(t, 0, 0.5)) * (1 - out)).toFixed(3); photoWrap.style.display = out >= 1 ? 'none' : '';
    photoWrap.style.filter = out > 0.01 ? `blur(${(out * 12).toFixed(1)}px)` : ''; }
  animKT(K1, t, 0.35, 2.3); animKT(K2, t, 0.8, 2.3);
  K3.forEach((k, i) => animKT(k, t, 2.4 + i * 0.25, T_INFO - 0.05));

  // info scene
  { const v = io(t, T_INFO + 0.3, T_TR - 0.1, 0.55); T(logo, { o: v.o, s: lerp(0.8, 1, E.back(P(t, T_INFO + 0.3, T_INFO + 0.85))), y: -30 * v.u, b: (1 - v.i) * 8 }); }
  animKT(K4, t, T_INFO + 0.7, T_TR - 0.1, 0.12);
  rows.forEach((r, i) => { const a = T_INFO + 1.05 + i * 0.35, v = io(t, a, T_TR - 0.1, 0.5);
    T(r, { o: v.o, x: (1 - v.i) * 60, y: -30 * v.u });
    r.querySelector('.ibox').style.transform = `scale(${lerp(0.5, 1, E.back(P(t, a, a + 0.45))).toFixed(3)})`; });

  // tracks scene
  animKT(K5, t, T_TR + 0.05, T_HOW - 0.2); animKT(K6, t, T_TR + 0.25, T_HOW - 0.2);
  { const g = E.io3(P(t, T_TR + 0.4, ITEM0 + 0.2)), u = E.io3(P(t, T_HOW - 0.5, T_HOW - 0.2));
    tline.style.transform = `scaleY(${g.toFixed(4)})`; tline.style.opacity = 1 - u; tline.style.display = g > 0 && u < 1 ? '' : 'none'; }
  items.forEach((it, i) => {
    const u = E.io3(P(t, T_HOW - 0.5, T_HOW - 0.2)), out = 1 - u;
    T(it.dot, { o: (t > it.a ? 1 : 0) * out, s: lerp(0.2, 1, E.back(P(t, it.a, it.a + 0.35))), r: 45 });
    const nv = E.o3(P(t, it.a + 0.05, it.a + 0.55)); T(it.num, { o: nv * out, x: (it.nameLeft ? 1 : -1) * (1 - nv) * -50, b: (1 - nv) * 8 });
    const bv = P(t, it.a + 0.15, it.a + 0.55); T(it.box, { o: E.o3(Math.min(1, bv * 2)) * out, s: lerp(0.4, 1, E.back(bv)) });
    T(it.nm, { o: out });
    it.ws.forEach((w, j) => { const p = E.o3(P(t, it.a + 0.25 + j * 0.07, it.a + 0.7 + j * 0.07));
      w.style.opacity = p; w.style.transform = `translateY(${((1 - p) * 30).toFixed(1)}px)`; w.style.filter = p < 1 ? `blur(${((1 - p) * 8).toFixed(1)}px)` : ''; });
  });

  // how scene
  { const v = io(t, T_HOW + 0.1, END - 0.05, 0.5); T(how, { o: v.o, s: lerp(0.6, 1, E.back(P(t, T_HOW + 0.1, T_HOW + 0.6))), y: -30 * v.u }); }
  animKT(K7, t, T_HOW + 0.35, END - 0.05); animKT(K8, t, T_HOW + 0.75, END - 0.05, 0.07);
  { const v = io(t, T_HOW + 1.2, END - 0.05, 0.5); T(chip, { o: v.o, y: (1 - v.i) * 30 - 20 * v.u }); }

  // CTA scene
  { const k = E.o3(P(t, END + 0.1, END + 0.9)); T(tagline, { o: k, y: (1 - k) * 30, s: lerp(1.06, 1, k), b: (1 - k) * 12 }); }
  frameRect.style.strokeDashoffset = (1 - E.io3(P(t, END + 0.4, END + 1.3))).toFixed(4);
  frame.style.display = t > END + 0.35 ? '' : 'none';
  corners.forEach((c, i) => { const a = END + 0.9 + i * 0.12, p = P(t, a, a + 0.4); T(c, { o: E.o3(Math.min(1, p * 2)), s: lerp(0.3, 1, E.back(p)) }); });
  { const p = P(t, END + 1.25, END + 1.75), pulse = t > END + 2.2 ? Math.max(0, Math.sin((t - END - 2.2) * 3.2)) : 0;
    T(cta, { o: E.o3(Math.min(1, p * 2)), s: lerp(0.7, 1, E.back(p)) * (1 + 0.02 * pulse) });
    cta.style.boxShadow = `0 18px 40px rgba(0,40,30,.28),0 0 ${18 + 26 * pulse}px rgba(1,170,107,${0.3 + 0.3 * pulse})`; }
  { const k = E.o3(P(t, END + 1.7, END + 2.2)); T(ctasub, { o: k, y: (1 - k) * 20 }); }
}

// ---------- sound cues
function buildCues() {
  cue(0.3, 'whoosh', 0.7); cue(0.8, 'whoosh', 0.8);
  [0, 1, 2].forEach(i => cue(2.4 + i * 0.25, 'pop', 0.6));
  cue(T_INFO - 0.3, 'swoosh', 0.8);
  cue(T_INFO + 0.3, 'pop', 0.9); cue(T_INFO + 0.7, 'whoosh', 0.6); [0, 1].forEach(i => cue(T_INFO + 1.05 + i * 0.35, 'pop', 0.7));
  cue(T_TR, 'whoosh', 1); cue(T_TR + 0.4, 'riser', 0.25);
  items.forEach(it => { cue(it.a, 'drop', 0.8); cue(it.a + 0.15, 'pop', 0.6); });
  cue(T_HOW - 0.1, 'whoosh', 1); cue(T_HOW + 0.1, 'pop', 0.9); cue(T_HOW + 1.2, 'check', 0.8);
  cue(END - 1.0, 'riser', 0.55); cue(END, 'impact', 0.45);
  corners.forEach((_, i) => cue(END + 0.9 + i * 0.12, 'blip', 0.7)); cue(END + 1.25, 'success', 0.8);
}

window.COMP = { W, H, FPS, DUR, FMT: 'v', frames: Math.round(DUR * FPS), CUES, MARKS: { steps: [4.5, 8.0, 11.0, 14.0, 16.0], sum: T_HOW, end: END, dur: DUR } };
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
