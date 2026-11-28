const {chromium}=require('playwright');const fs=require('fs');
const [svgPath,out]=process.argv.slice(2);const svg=fs.readFileSync(svgPath,'utf8');
const B64='data:image/svg+xml;base64,'+Buffer.from(svg).toString('base64');
const jobs=[ // name,size,bg,scale,mono
 ['axe.png',1024,null,1],['icon.png',1024,'radial-gradient(circle at 50% 40%,#3b2a1f,#120c08)',0.86],
 ['splash-icon.png',1024,null,0.9],['android-icon-foreground.png',512,null,0.6],
 ['android-icon-monochrome.png',432,null,0.6,true],['favicon.png',48,'#1a120c',0.95],
];
(async()=>{const b=await chromium.launch();const p=await b.newPage();
for(const [n,s,bg,sc,mono] of jobs){await p.setViewportSize({width:s,height:s});
 await p.setContent(`<html><body style="margin:0;background:${bg||'transparent'};width:${s}px;height:${s}px;display:flex;align-items:center;justify-content:center">
 <img src="${B64}" style="width:${s*sc}px;height:${s*sc}px;${mono?'filter:brightness(0) invert(1)':''}"></body></html>`);
 await p.waitForTimeout(100);await p.screenshot({path:out+'/'+n,omitBackground:!bg});}
await b.close();})();
