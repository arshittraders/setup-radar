// Aarav Jaiswal Trader — market update short. usage: node ajt/render.js ajt/d01  (needs <dir>/lines.json, <dir>/scenes.js, <dir>/vo/<tag>-*.mp3 + -segs.json)
const fs = require('fs'), path = require('path'), { execFileSync, spawn } = require('child_process');
const { chromium } = require('playwright');
const dir = path.resolve(process.argv[2]); const FPS = 30;
const lines = JSON.parse(fs.readFileSync(path.join(dir, 'lines.json'), 'utf8'));
const META = require(path.join(dir, 'scenes.js'));
const vo = fs.readdirSync(path.join(dir, 'vo')).find(f => /\.mp3$/.test(f) && !/-src\.mp3$/.test(f));
const segsF = fs.readdirSync(path.join(dir, 'vo')).find(f => /-segs\.json$/.test(f));
let segs = JSON.parse(fs.readFileSync(path.join(dir, 'vo', segsF), 'utf8'));
segs = segs.map(s => Array.isArray(s) ? { s: s[0], e: s[1] } : { s: s.start ?? s.s, e: s.end ?? s.e });
const TEMPO = Number(process.env.TEMPO || 1.08), LEAD = 0.3;
const dur = f => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString().trim());
// voice: faster + clean
const v = path.join(dir, 'v.wav');
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(dir, 'vo', vo), '-af', `atempo=${TEMPO},equalizer=f=3000:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=3:makeup=3,loudnorm=I=-14:TP=-1.5`, '-ar', '44100', v]);
const VD = dur(v); const TOTAL = VD + LEAD + 1.4;
const scenes = lines.map((txt, i) => {
  const sg = segs[i] || { s: i * VD / lines.length, e: (i + 1) * VD / lines.length };
  const s = LEAD + sg.s / TEMPO, e = LEAD + sg.e / TEMPO;
  const ws = txt.replace(/[!?,।]/g, m => m).split(/\s+/).filter(Boolean); const tot = ws.reduce((a, w) => a + w.length + 1, 0);
  let acc = 0; const words = ws.map(w => { const a = s + (e - s) * acc / tot; acc += w.length + 1; return { w, s: a, e: s + (e - s) * acc / tot }; });
  return { start: s, end: i === lines.length - 1 ? TOTAL : (segs[i + 1] ? LEAD + segs[i + 1].s / TEMPO : e + 0.2), words, html: META.scenes[i] };
});
const mus = path.join(dir, 'music.wav');
execFileSync('node', [path.join(__dirname, '..', 'shorts', 'music.js'), TOTAL.toFixed(2), mus, String(META.variant || 1)]);
execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', v, '-i', mus, '-filter_complex',
  `[0:a]adelay=${LEAD * 1000}|${LEAD * 1000},aformat=channel_layouts=stereo,asplit=2[vo][sc];[1:a]volume=0.30[m];[m][sc]sidechaincompress=threshold=0.04:ratio=5:attack=15:release=250[md];[vo][md]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]`,
  '-map', '[a]', '-t', TOTAL.toFixed(2), '-c:a', 'aac', '-b:a', '192k', path.join(dir, 'audio.m4a')]);
(async () => {
  const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.join(__dirname, 'tpl.html')); await pg.evaluate(() => document.fonts.ready);
  await pg.evaluate(d => window.setup(d), { date: META.date, total: TOTAL, scenes });
  const out = path.join(dir, 'out.mp4');
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-i', path.join(dir, 'audio.m4a'),
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-t', TOTAL.toFixed(2), '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  let ffDone = false; ff.on('exit', () => { ffDone = true; });
  const N = Math.ceil(TOTAL * FPS);
  for (let f = 0; f < N; f++) {
    await pg.evaluate(x => window.render(x), f / FPS);
    const buf = await pg.screenshot({ type: 'jpeg', quality: 88 });
    if (ffDone) break;
    if (!ff.stdin.write(buf)) await new Promise(r => { ff.stdin.once('drain', r); ff.once('exit', r); });
    if (process.env.STILLS && f % Math.round(FPS * 4) === 0) fs.writeFileSync(path.join(dir, `st${f}.jpg`), buf);
    if (f % 300 === 0) console.log('frame', f, '/', N);
    if (f === Math.round(1.5 * FPS)) fs.writeFileSync(path.join(dir, 'thumb.jpg'), buf);
  }
  const closed = ffDone ? Promise.resolve() : new Promise((r, j) => ff.on('exit', c => c ? j(new Error('ffmpeg ' + c)) : r())); ff.stdin.end(); await closed;
  console.log('done', out, TOTAL.toFixed(1) + 's'); setTimeout(() => process.exit(0), 5000); br.close().then(() => process.exit(0));
})().catch(e => { console.error(e); process.exit(1); });
