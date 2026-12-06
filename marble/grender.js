const { chromium } = require('/home/claude/setup-radar/node_modules/playwright');const { spawn } = require('child_process');const fs=require('fs');
(async()=>{const [q,tag]=process.argv.slice(2);const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:720,height:1280}});
await p.goto('http://127.0.0.1:8765/marble/grow.html?'+q);await p.waitForFunction(()=>window.ready,null,{timeout:120000});
const info=await p.evaluate(()=>window.INFO);fs.writeFileSync(`/tmp/marble/${tag}.json`,JSON.stringify({info,ev:await p.evaluate(()=>window.EVENTS)}));
const N=Math.round(info.DUR*30);
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','30','-i','-','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p',`/tmp/marble/${tag}-v.mp4`],{stdio:['pipe','inherit','inherit']});
for(let i=0;i<N;i++){await p.evaluate(x=>draw(x),i/30);const buf=await p.screenshot({type:'jpeg',quality:94});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r))}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('done',tag,N)})();
