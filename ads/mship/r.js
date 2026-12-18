const {chromium}=require(process.env.PW||'playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/scene.html');await p.waitForFunction('window.ready');await p.evaluate('document.fonts.ready');
const ts=process.argv[2]?process.argv[2].split(',').map(Number):null;fs.mkdirSync('f',{recursive:true});
if(!ts)fs.writeFileSync('sfx.json',JSON.stringify(await p.evaluate('SFX')));
const N=ts?ts.length:Math.ceil(await p.evaluate('TOTAL')*30);
for(let i=0;i<N;i++){const t=ts?ts[i]:i/30;await p.evaluate(t=>render(t),t);await p.screenshot({path:ts?`s${i}.jpg`:`f/${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:86});}
await b.close()})();
