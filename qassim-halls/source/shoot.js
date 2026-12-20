// usage: node shoot.js page.html out.png [scale]
// The page is laid out at 1125x2000 CSS px; scale 1.92 gives a 2160x3840 (4K portrait) PNG.
const {chromium}=require('playwright');
(async()=>{const [,,inp,out,scale]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1125,height:2000},deviceScaleFactor:parseFloat(scale||'1')});
await p.goto('file://'+inp);await p.waitForSelector('body[data-ready]');await p.waitForTimeout(150);
await p.screenshot({path:out,clip:{x:0,y:0,width:1125,height:2000}});await b.close();})();
