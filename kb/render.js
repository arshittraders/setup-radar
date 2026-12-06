// node kb/render.js N [fromSec toSec step]  → kb/out/kbN.mp4 (or PNG stills when a range is given)
const { chromium } = require('playwright'); const { spawn, execFileSync } = require('child_process'); const fs = require('fs'), path = require('path');
const N = process.argv[2], D = __dirname, O = D + '/out', TL = JSON.parse(fs.readFileSync(`${O}/tl${N}.json`, 'utf8')), FPS = 30;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.addInitScript(tl => { window.TL = tl; }, TL);
  await p.goto('file://' + path.join(D, 'tpl.html')); await p.evaluate(() => window.ready);
  if (process.argv[3]) {   // stills for checking
    for (let t = +process.argv[3]; t <= +process.argv[4]; t += +process.argv[5]) { await p.evaluate(t => render(t), t); await p.screenshot({ path: `${O}/s${N}_${t.toFixed(1)}.png` }); }
    await b.close(); return;
  }
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${O}/a${N}.wav`, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '160k', `${O}/a${N}.m4a`]);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-i', `${O}/a${N}.m4a`,
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(FPS),
    '-c:a', 'copy', '-shortest', '-movflags', '+faststart', `${O}/kb${N}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(TL.dur * FPS);
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => render(t), i / FPS);
    const buf = await p.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(N, i, '/', n);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log('done', `${O}/kb${N}.mp4`);
})();
