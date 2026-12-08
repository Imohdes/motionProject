// Render the Liqaa-branded visitor journey map to PDF (portrait + landscape).
//   node journey/render.mjs
// Two passes per page: (1) everything except text is rendered to a high-res JPEG (glass panels,
// gradients, map, logos); (2) the text is laid over that image as real vector text. The PDF therefore
// has the translucent look but contains no transparency groups (which some viewers show as dark squares).
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { serve } from '../scripts/serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = fileURLToPath(new URL('..', import.meta.url));
mkdirSync(`${ROOT}out/tmp_journey`, { recursive: true });
const { srv, url } = await serve();
const browser = await chromium.launch();
async function open(o, w, h, q, dsf) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dsf });
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  await page.goto(`${url}/journey/journey.html?o=${o}${q}`);
  await page.evaluate(() => window.journeyReady);
  return page;
}
for (const [o, w, h, name] of [['v', 720, 1280, 'Portrait'], ['h', 1280, 720, 'Landscape']]) {
  const bgFile = `out/tmp_journey/bg_${o}.jpg`;
  const bg = await open(o, w, h, '&layer=bg', 3);
  await bg.screenshot({ path: `${ROOT}${bgFile}`, type: 'jpeg', quality: 93 });
  await bg.close();
  const fg = await open(o, w, h, `&layer=fg&bg=/${bgFile}`, 2);
  await fg.pdf({ path: `${ROOT}out/Qassim_Visitor_Journey_Map_${name}.pdf`, width: `${w / 96}in`, height: `${h / 96}in`, printBackground: true, pageRanges: '1' });
  await fg.screenshot({ path: `${ROOT}out/journey_map_${name.toLowerCase()}.png` });
  await fg.close();
  console.log('wrote', name);
}
await browser.close(); srv.close();
