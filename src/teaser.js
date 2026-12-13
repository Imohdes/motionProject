/* لقاءات القصيم 26 — TikTok teaser (final script, 23 s, voice-over recorded separately)
 *  0–5   لقاء يصنع الفرق            (photo opening)
 *  5–8   وجهتنا القصيم              (line-art Qassim landmarks)
 *  8–14  معرفة • تواصل • تطور مهني   (three line icons, one per VO phrase)
 * 14–20  date • time • place boxes   (from the supplied overlay, replaces «لقاءات القصيم 2026»)
 * 20–25  key visual «خطوات تبدأ بلقاء» → register QR
 * Logos (top) and partner logos + social handle (bottom) come from the supplied overlay.
 * URL param: time=<text> adds the opening-hours row.
 */
(() => {
'use strict';
const Q = new URLSearchParams(location.search);
const FPS = 30, W = 1080, H = 1920;
const IMG = '../assets/img/';
const TIME = Q.get('time') || '';

const S2 = 5, S3 = 8, S4 = 14, S5 = 20, QR_T = 21.7, DUR = 25;
const S3_ITEMS = [8.3, 10.3, 12.3];

// ------------------------------------------------------------------ utils
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const P = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, x) => a + (b - a) * x;
const E = {
  o2: x => 1 - (1 - x) * (1 - x), o3: x => 1 - Math.pow(1 - x, 3), i2: x => x * x,
  io3: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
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
function io(t, a, b, din = 0.45, dout = 0.35) { const i = E.o3(P(t, a, a + din)), u = E.io3(P(t, b - dout, b)); return { i, u, o: i * (1 - u) }; }
const CUES = []; const cue = (t, type, v = 1) => CUES.push({ t: +t.toFixed(3), type, v });

// ================================================================== BUILD
const root = document.getElementById('root');
add(root, `<div id="bg"></div>`); add(root, `<div id="bgshade"></div>`);
const bgEl = root.querySelector('#bg');

// line-art Qassim landmarks
const la = add(root, `<svg id="lineart" viewBox="0 0 1080 460"></svg>`);
{
  const paths = ['M40 440 H1040', 'M120 440 V330 H470 V440'];
  let cren = 'M120 330'; for (let x = 120; x < 470; x += 22) cren += ` L${x + 11} 316 L${x + 22} 330`; paths.push(cren);
  paths.push('M140 440 V250 H205 V440', 'M140 250 L150 236 L160 250 L172 236 L184 250 L194 236 L205 250');
  paths.push('M395 440 V270 H455 V440', 'M395 270 L405 256 L415 270 L425 256 L435 270 L445 256 L455 270');
  paths.push('M270 440 V392 A25 25 0 0 1 320 392 V440');
  for (const x of [230, 350]) paths.push(`M${x} 380 L${x + 9} 366 L${x + 18} 380 V396 H${x} Z`);
  paths.push('M560 440 L586 150 L616 150 L642 440', 'M586 150 L601 118 L616 150');
  for (const y of [230, 300, 370]) paths.push(`M596 ${y} V${y + 22} M606 ${y} V${y + 22}`);
  paths.push('M790 440 L808 208 M854 440 L836 208', 'M772 440 H872');
  paths.push('M822 140 m-74 0 a74 74 0 1 0 148 0 a74 74 0 1 0 -148 0', 'M750 152 Q822 172 894 152');
  for (const [x, h, f] of [[500, 120, 1], [960, 150, -1], [1010, 105, 1]]) {
    const top = 440 - h; paths.push(`M${x} 440 Q${x + 6 * f} ${440 - h / 2} ${x + 14 * f} ${top}`);
    const cx = x + 14 * f, cy = top;
    for (const [dx, dy] of [[-46, 14], [-34, -10], [0, -22], [34, -10], [46, 14]]) paths.push(`M${cx} ${cy} Q${cx + dx * 0.6} ${cy + dy - 14} ${cx + dx} ${cy + dy}`);
  }
  la.innerHTML = paths.map(d => `<path d="${d}" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>`).join('');
}
const laPaths = $$('path', la);
la.style.bottom = '178px';   // keep the drawing above the partner logos / social row

// photo opening
const photoWrap = add(root, `<div style="position:absolute;inset:0"><div id="photo"></div><div id="photoshade"></div></div>`);
const photo = photoWrap.querySelector('#photo');

function KT(words, cls, y) {
  const e = add(root, `<div class="kt ${cls}">${words.map(([w, c]) => `<span class="w${c ? ' ' + c : ''}">${w}</span>`).join(' ')}</div>`);
  e.style.top = y + 'px'; e.style.transform = 'translateY(-50%)';
  return { e, ws: $$('.w', e) };
}
function animKT(k, t, a, b, stagger = 0.09) {
  const vis = t > a - 0.01 && t < b + 0.01; k.e.style.display = vis ? '' : 'none'; if (!vis) return;
  const u = E.io3(P(t, b - 0.3, b));
  k.ws.forEach((w, i) => { const p = E.o3(P(t, a + i * stagger, a + i * stagger + 0.45));
    w.style.opacity = p * (1 - u); w.style.transform = `translateY(${((1 - p) * 46 - u * 30).toFixed(1)}px) scale(${lerp(1.15, 1, p).toFixed(3)})`;
    w.style.filter = p < 1 || u > 0 ? `blur(${((1 - p) * 10 + u * 6).toFixed(1)}px)` : ''; });
}

// 0–5  لقاء يصنع الفرق
const K1 = KT([['لقاء']], 'mid', 400);
const K2 = KT([['يصنع'], ['الفرق', 'hl']], 'big', 510);

// 5–8  وجهتنا القصيم
const pin = add(root, `<div class="ibox a" style="width:150px;height:150px;border-radius:34px">${ic('map-pin')}</div>`);
pin.querySelector('.ic').style.width = pin.querySelector('.ic').style.height = '74px'; place(pin, 540, 650);
const K3 = KT([['وجهتنا']], 'mid', 850);
const K4 = KT([['القصيم', 'hl']], 'big', 980);
K4.e.style.fontSize = '140px';

// 8–14  معرفة • تواصل • تطور مهني
const PILLARS = [['book-open', 'معرفة'], ['users', 'تواصل'], ['trending-up', 'تطور مهني']];
const pillars = PILLARS.map(([icon, label], i) => {
  const x = 800 - i * 260;
  const box = add(root, `<div class="ibox a" style="width:170px;height:170px;border-radius:38px">${ic(icon)}</div>`);
  box.querySelector('.ic').style.width = box.querySelector('.ic').style.height = '84px'; place(box, x, 860);
  const lb = add(root, `<div class="a" style="font-size:50px;font-weight:700;white-space:nowrap">${label}</div>`); place(lb, x, 1020);
  const dot = i < 2 ? add(root, `<div class="a" style="width:14px;height:14px;border-radius:50%;background:var(--mint)"></div>`) : null;
  if (dot) place(dot, x - 130, 860);
  return { box, lb, dot, a: S3_ITEMS[i] };
});

// 14–20  date • time • place — glass boxes from the supplied overlay (assets/src/teaser_overlay.ai)
const TZ = IMG + 'teaser/';
const boxes = [['box_date', 816, 1044], ['box_time', 541, 1044], ['box_place', 264, 1044]].map(([n, x, y]) => {
  const e = add(root, `<img class="a" src="${TZ}${n}.png" style="width:272.5px">`); place(e, x, y); return e; });

// 20–25  key visual (split into layers, see scripts/prep_endcard.py) → QR to register
const F = 1080 / 1125;
const hero = add(root, `<img class="a" src="${IMG}end_hero.png" style="width:${1102 * F}px">`);
const tagline = add(root, `<img class="a" src="${IMG}end_tagline.png" style="width:${739 * F}px">`);
const HERO0 = { x: 540 + (551 - 562.5) * F, y: (814 + 1760) / 2 * F }, TAG0 = { x: 540 + (561.5 - 562.5) * F, y: (361 + 740) / 2 * F };
place(hero, HERO0.x, HERO0.y); place(tagline, TAG0.x, TAG0.y);
const qr = add(root, `<img class="a" src="${TZ}qr.png" style="width:430px">`); place(qr, 540, 925);

// persistent brand frame from the overlay: event logo (top) + partner logos and social handle (bottom)
const topLogo = add(root, `<img class="a" src="${TZ}logo.png" style="width:250px">`); place(topLogo, 925, 97.5);
const botLogos = add(root, `<img class="a" src="${TZ}logos_bottom.png" style="width:400px">`); place(botLogos, 850, 1820);
const social = add(root, `<img class="a" src="${TZ}social.png" style="width:240px">`); place(social, 150, 1857.5);

// ================================================================== RENDER
function render(t) {
  bgEl.style.transform = `scale(${(1.03 + 0.02 * Math.sin(t * 0.2)).toFixed(4)}) translate(${(Math.sin(t * 0.15) * 10).toFixed(1)}px,${(Math.cos(t * 0.12) * 12).toFixed(1)}px)`;
  laPaths.forEach((p, i) => { const a = S2 + 0.1 + (i / laPaths.length) * 1.3; p.style.strokeDashoffset = (1 - E.io3(P(t, a, a + 0.7))).toFixed(4); });
  la.style.opacity = (1 - E.io3(P(t, S5 - 0.2, S5 + 0.5))).toFixed(3);

  // photo: slow push-in, then a quicker zoom toward the faces before the cut (as in the reference)
  { const k = P(t, 0, S2), zoom = E.io3(P(t, 3.6, S2)), out = E.io3(P(t, S2 - 0.35, S2 + 0.3));
    photo.style.transform = `scale(${(lerp(1.0, 1.08, E.o2(k)) + 0.22 * zoom).toFixed(4)}) translateY(${(-20 * k + 120 * zoom).toFixed(1)}px)`;
    photoWrap.style.opacity = (E.o3(P(t, 0, 0.4)) * (1 - out)).toFixed(3); photoWrap.style.display = out >= 1 ? 'none' : '';
    photoWrap.style.filter = out > 0.01 ? `blur(${(out * 12).toFixed(1)}px)` : ''; }
  animKT(K1, t, 0.3, 3.7); animKT(K2, t, 0.7, 3.7);

  // وجهتنا القصيم
  { const v = io(t, S2 + 0.15, S3 - 0.05, 0.5); T(pin, { o: v.o, s: lerp(0.4, 1, E.back(P(t, S2 + 0.15, S2 + 0.65))), y: -30 * v.u + Math.sin((t - S2) * 5) * 6 * (1 - P(t, S2 + 0.65, S2 + 1.4)) }); }
  animKT(K3, t, S2 + 0.35, S3 - 0.05); animKT(K4, t, S2 + 0.6, S3 - 0.05);

  // pillars
  pillars.forEach((p, i) => {
    const bv = P(t, p.a, p.a + 0.5), u = E.io3(P(t, S4 - 0.4, S4 - 0.05));
    T(p.box, { o: E.o3(Math.min(1, bv * 2)) * (1 - u), s: lerp(0.4, 1, E.back(bv)), y: -30 * u });
    const lv = E.o3(P(t, p.a + 0.2, p.a + 0.65)); T(p.lb, { o: lv * (1 - u), y: (1 - lv) * 30 - 30 * u, b: (1 - lv) * 8 });
    if (p.dot) { const dv = P(t, pillars[i + 1].a - 0.1, pillars[i + 1].a + 0.2); T(p.dot, { o: E.o3(dv) * (1 - u), s: lerp(0.2, 1, E.back(dv)) }); }
  });

  // date • time • place (right to left)
  boxes.forEach((e, i) => { const a = S4 + 0.25 + i * 0.4, v = io(t, a, S5 - 0.05, 0.5), p = P(t, a, a + 0.5);
    T(e, { o: v.o, s: lerp(0.6, 1, E.back(p)), y: (1 - v.i) * 40 - 30 * v.u, b: (1 - v.i) * 6 }); });

  // key visual in, then it opens up to make room for the QR
  { const q = E.io3(P(t, QR_T, QR_T + 0.7));
    const hk = E.o3(P(t, S5 + 0.05, S5 + 1.1)); T(hero, { o: hk, x: 0, y: (1 - hk) * 90 + q * 225, s: lerp(1.06, 1, hk) * lerp(1, 0.70, q) });
    const tk = E.o3(P(t, S5 + 0.35, S5 + 1.15)); T(tagline, { o: tk, y: (1 - tk) * 34 - q * 160, s: lerp(1.06, 1, tk) * lerp(1, 0.74, q), b: (1 - tk) * 12 });
    const qp = P(t, QR_T + 0.35, QR_T + 0.9); T(qr, { o: E.o3(Math.min(1, qp * 2)), s: lerp(0.6, 1, E.back(qp)) * (1 + 0.012 * Math.max(0, Math.sin((t - QR_T - 1) * 3.2))) }); }
  // brand frame (from the overlay) stays on once the photo opening is over
  { const k = E.o3(P(t, S2 + 0.2, S2 + 0.9)); T(topLogo, { o: k, y: (1 - k) * -20 }); T(botLogos, { o: k, y: (1 - k) * 20 }); T(social, { o: k, y: (1 - k) * 20 }); }
}

function buildCues() {
  cue(0.3, 'whoosh', 0.7); cue(0.7, 'whoosh', 0.9);
  cue(S2 - 0.35, 'swoosh', 0.8); cue(S2 + 0.15, 'drop', 0.9); cue(S2 + 0.6, 'whoosh', 0.9);
  pillars.forEach(p => { cue(p.a, 'pop', 0.8); cue(p.a + 0.2, 'whoosh', 0.5); });
  cue(S4 - 0.05, 'whoosh', 0.9); boxes.forEach((_, i) => cue(S4 + 0.25 + i * 0.4, 'pop', 0.75));
  cue(S5 - 1.0, 'riser', 0.5); cue(S5, 'impact', 0.45); cue(S5 + 0.5, 'whoosh', 0.6);
  cue(QR_T, 'swoosh', 0.6); cue(QR_T + 0.4, 'success', 0.8);
}

window.COMP = { W, H, FPS, DUR, FMT: 'v', frames: Math.round(DUR * FPS), CUES, MARKS: { steps: [1.0, 5.0, 8.0, 11.0, 14.0], sum: 17.0, end: S5, dur: DUR } };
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
