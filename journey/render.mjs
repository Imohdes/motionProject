// Render the Liqaa-branded visitor journey map to PDF (portrait + landscape) and PNG previews.
//   node journey/render.mjs            → out/journey_map_portrait.pdf, out/journey_map_landscape.pdf
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { serve } from '../scripts/serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = fileURLToPath(new URL('..', import.meta.url));
mkdirSync(`${ROOT}out`, { recursive: true });
const { srv, url } = await serve();
const browser = await chromium.launch();
for (const [o, w, h, name] of [['v', 720, 1280, 'portrait'], ['h', 1280, 720, 'landscape']]) {
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 2 });
  page.on('pageerror', e => console.error('[pageerror]', e.message));
  await page.goto(`${url}/journey/journey.html?o=${o}`);
  await page.evaluate(() => window.journeyReady);
  await page.screenshot({ path: `${ROOT}out/journey_map_${name}.png` });
  await page.pdf({ path: `${ROOT}out/Qassim_Visitor_Journey_Map_${name[0].toUpperCase() + name.slice(1)}.pdf`, width: `${w / 96}in`, height: `${h / 96}in`, printBackground: true, pageRanges: '1' });
  console.log('wrote', name);
  await page.close();
}
await browser.close(); srv.close();
