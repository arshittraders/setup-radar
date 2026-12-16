import { startStaticServer } from "./server.mjs";
import { launchHeadlessBrowser } from "./browser.mjs";
const ts=process.argv[2].split(',').map(Number);
const srv=await startStaticServer({});const b=await launchHeadlessBrowser();const p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>{if(m.type()=='error')console.log('CE',m.text())});
await p.goto(`${srv.baseUrl}/projects/ghar/index.html?aspect=9:16&capture=1`);await p.waitForTimeout(4000);
for(const [i,t] of ts.entries()){await p.evaluate(t=>window.seekTo(t),t);await p.waitForTimeout(300);await p.screenshot({path:`/home/claude/exo/g${i}.jpg`,type:'jpeg',quality:85});}
await b.close();srv.close?.();process.exit(0);
