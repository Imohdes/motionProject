const {chromium}=require('playwright');
(async()=>{const [,,inp,out]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1125,height:2000},deviceScaleFactor:1});
await p.goto('file://'+inp);await p.waitForSelector('body[data-ready]');await p.waitForTimeout(150);
await p.screenshot({path:out,clip:{x:0,y:0,width:1125,height:2000}});await b.close();})();
