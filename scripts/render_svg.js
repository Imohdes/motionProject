// Render SVG files to PNG with Chromium (keeps transparency).
// Usage: node render_svg.js in1.svg out1.png [in2.svg out2.png ...]
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const args = process.argv.slice(2);
  if (args.length === 0 || args.length % 2) {
    console.error('usage: node render_svg.js in.svg out.png [...]');
    process.exit(1);
  }
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (let i = 0; i < args.length; i += 2) {
    const svg = fs.readFileSync(args[i], 'utf8');
    const w = parseInt(svg.match(/width="(\d+)"/)[1], 10);
    const h = parseInt(svg.match(/height="(\d+)"/)[1], 10);
    await page.setViewportSize({ width: w, height: h });
    await page.setContent(
      `<!DOCTYPE html><html><head><style>html,body{margin:0;padding:0;background:transparent}` +
      `svg{display:block}</style></head><body>${svg}</body></html>`
    );
    await page.screenshot({ path: args[i + 1], omitBackground: true, clip: { x: 0, y: 0, width: w, height: h } });
    console.log('rendered', args[i + 1]);
  }
  await browser.close();
})();
