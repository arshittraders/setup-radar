// node render.js <scenes.js> <voicedir> <atempo> <out.mp4> [testtimes]
const { chromium } = require('playwright'); const { execFileSync, spawn } = require('child_process'); const fs = require('fs');
const [SCN, VD, AT, OUT, TEST] = process.argv.slice(2); const D = __dirname, WK = D + '/wk_' + require('path').basename(OUT, '.mp4');
fs.mkdirSync(WK, { recursive: true }); fs.copyFileSync(SCN, D + '/scenes.js');
const files = fs.readdirSync(VD).filter(f => /^tn-l\d+\.mp3$/.test(f)).sort((a, b) => +a.match(/\d+/)[0] - +b.match(/\d+/)[0]);
const dur = f => +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString();
let t = 0.5; const TM = [], parts = [];
files.forEach((f, i) => { const o = `${WK}/l${i}.wav`; execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${VD}/${f}`, '-af', `atempo=${AT}`, '-ar', '44100', '-ac', '1', o]); const d = dur(o);
  TM.push({ start: i ? t - .3 : 0, vs: t, ve: t + d }); parts.push([o, t]); t += d + (i === files.length - 2 ? .6 : .4); });
const TOTAL = +(TM[TM.length - 1].ve + 2.2).toFixed(2); TM.forEach((s, i) => s.end = i < TM.length - 1 ? TM[i + 1].start : TOTAL);
fs.writeFileSync(WK + '/tm.json', JSON.stringify({ TM, parts, TOTAL })); console.log('total', TOTAL);
(async () => {
  const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + D + '/base.html'); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300); await pg.evaluate(tm => window.setT(tm), TM);
  if (TEST) { for (const tt of TEST.split(',').map(Number)) { await pg.evaluate(v => window.render(v), tt); await pg.screenshot({ path: `${WK}/f_${tt}.jpg`, type: 'jpeg', quality: 60 }); } await br.close(); return; }
  const enc = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '5M', '-bufsize', '10M', '-pix_fmt', 'yuv420p', WK + '/v.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
  const NF = Math.round(TOTAL * 30); for (let f = 0; f < NF; f++) { await pg.evaluate(v => window.render(v), f / 30); const img = await pg.screenshot({ type: 'jpeg', quality: 88 }); if (!enc.stdin.write(img)) await new Promise(r => enc.stdin.once('drain', r)); }
  enc.stdin.end(); await new Promise(r => enc.on('close', r)); await br.close();
  execFileSync('python3', [D + '/mix.py', WK]);
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', WK + '/v.mp4', '-i', WK + '/vo.wav', '-i', WK + '/m.wav', '-filter_complex', '[1:a]loudnorm=I=-15:TP=-1.5,asplit[v1][v2];[2:a]volume=0.9[m];[m][v1]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[md];[v2][md]amix=inputs=2:normalize=0:duration=first[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT]);
  console.log('done', OUT);
})().catch(e => { console.error(e); process.exit(1); });
