// Render HTML pages to PNG with Chromium (Playwright).
//
//   node scripts/render_html.js jobs.json
//
// jobs.json: [{"html": "/abs/page.html", "out": "/abs/out.png", "w": 1200, "h": 2000,
//              "only": null | "layer-id", "transparent": false}, ...]
// "only" renders a single layer group (every other [data-layer] is hidden), on a
// transparent page: that is how the PSD layers are made.
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (const job of jobs) {
    await page.setViewportSize({ width: job.w, height: job.h });
    await page.goto('file://' + job.html, { waitUntil: 'load' });
    await page.evaluate(async (only) => {
      await document.fonts.ready;
      await Promise.all([...document.images].map((im) => im.decode().catch(() => {})));
      if (only) {
        document.documentElement.style.background = 'transparent';
        document.body.style.background = 'transparent';
        for (const el of document.querySelectorAll('[data-layer]')) {
          el.style.visibility = el.dataset.layer === only ? 'visible' : 'hidden';
        }
      }
    }, job.only || null);
    await page.screenshot({
      path: job.out,
      clip: { x: 0, y: 0, width: job.w, height: job.h },
      omitBackground: !!job.only || !!job.transparent,
    });
    console.log('rendered', job.out);
  }
  await browser.close();
})();
