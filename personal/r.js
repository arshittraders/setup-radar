const {chromium}=require(process.env.PW);const fs=require('fs');
(async()=>{const mode=process.argv[2];fs.copyFileSync(`data-${mode}.js`,'data.js');const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto('file://'+__dirname+'/scene.html');await p.waitForFunction('window.ready');await p.evaluate('document.fonts.ready');
const ts=process.argv[3]?process.argv[3].split(',').map(Number):null;const dir='f'+mode;fs.mkdirSync(dir,{recursive:true});
if(!ts)fs.writeFileSync(`sfx-${mode}.json`,JSON.stringify(await p.evaluate('SFX')));
const N=ts?ts.length:Math.ceil(await p.evaluate('TOTAL')*30);
for(let i=0;i<N;i++){const t=ts?ts[i]:i/30;await p.evaluate(t=>render(t),t);await p.screenshot({path:ts?`s${mode}${i}.jpg`:`${dir}/${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:86});}
await b.close()})();
