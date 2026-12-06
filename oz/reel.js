// OrthoZing reel renderer: node oz/reel.js oz/spec-<id>.json out.mp4 [frames: "3,9,15" → PNG test frames only]
// spec: {voice_dir, prefix (e.g. d07a_l), mood, scenes:[{type, line, ...}]} — scene starts when its voice line starts.
const fs = require('fs'), path = require('path'), { execFileSync, spawn } = require('child_process'), { chromium } = require('playwright');
const [SPEC, OUT, TEST] = process.argv.slice(2), sp = JSON.parse(fs.readFileSync(SPEC, 'utf8'));
const FPS = 30, GAP = sp.gap || 0.4, START = 0.6, TAIL = sp.tail || 2.4;
const dur = (f) => parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());
const files = fs.readdirSync(sp.voice_dir).filter((f) => f.startsWith(sp.prefix) && f.endsWith('.mp3')).sort().map((f) => path.join(sp.voice_dir, f));
let t = START; const lines = files.map((f) => { const d = dur(f), l = { file: f, at: +t.toFixed(3), d }; t += d + GAP; return l; });
const total = +(t - GAP + TAIL).toFixed(2);
const scenes = sp.scenes.map((s, i) => ({ ...s, at: i === 0 ? 0 : lines[s.line].at - 0.15 }));
const lift = lines[sp.lift_line != null ? sp.lift_line : Math.floor(lines.length / 2)].at - 0.3;
console.log('lines', lines.map((l) => l.d.toFixed(2)).join(' '), 'total', total);
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + path.resolve(__dirname, 'page.html')); await p.evaluate((s) => window.setSpec(s), { scenes });
  await p.evaluate(() => document.fonts.ready);
  if (TEST) { for (const s of TEST.split(',')) { await p.evaluate((x) => window.R(x), +s); await p.waitForTimeout(60); await p.screenshot({ path: `${OUT}-t${s}.png` }); } await b.close(); return; }
  fs.writeFileSync(OUT + '.tl.json', JSON.stringify({ dur: total, mood: sp.mood, lift, lines }));
  execFileSync('python3', [path.join(__dirname, 'audio.py'), OUT + '.tl.json', OUT + '.wav'], { stdio: 'inherit' });
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-i', OUT + '.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p',
    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round(total * FPS);
  // preload images once
  await p.evaluate(() => Promise.all(['img/joint.jpg', 'img/uri.jpg', 'img/carti.jpg', 'img/flexi.jpg', 'img/logo.png'].map((s) => new Promise((r) => { const i = new Image(); i.onload = r; i.onerror = r; i.src = s; }))));
  for (let i = 0; i < n; i++) {
    await p.evaluate((x) => window.R(x), i / FPS);
    const buf = await p.screenshot({ type: 'jpeg', quality: 90 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log('frame', i, '/', n);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await b.close(); console.log('done', OUT, total);
})().catch((e) => { console.error(e); process.exit(1); });
