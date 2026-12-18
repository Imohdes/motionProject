// Render preview stills: node scripts/stills.mjs <fmt v|h|p|compname> <outdir> t1 t2 ...
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { mkdirSync } from 'node:fs';
import { serve } from './serve.mjs';
const [fmt = 'v', out = 'out/stills', ...ts] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const { srv, url } = await serve();
const browser = await chromium.launch();
const W = fmt === 'h' ? 1920 : 1080, H = fmt === 'h' ? 1080 : fmt === 'p' ? 1350 : 1920;
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.on('console', m => console.log('[page]', m.text()));
page.on('pageerror', e => console.log('[pageerror]', e.message));
const [name, qs = ''] = fmt.split('?');
await page.goto(!['v', 'h', 'p'].includes(name) ? `${url}/src/${name}.html${qs ? '?' + qs : ''}` : `${url}/src/index.html?fmt=${name}${qs ? '&' + qs : ''}`);
await page.evaluate(() => window.compReady);
for (const t of ts) {
  await page.evaluate(t => window.renderTime(t), +t);
  await page.screenshot({ path: `${out}/${name}_${String(t).padStart(5, '0')}.png` });
}
await browser.close(); srv.close();
console.log('done', ts.length);
