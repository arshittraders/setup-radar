// Paper cut-out horror reel. VOICE=voice.mp3 SEGS=segs.json [SCRIPT=script.json] [F0= F1=] node render.js out.mp4
// MODE=audio → only mix.wav (voice + CC0 sfx + code-made drone/flute bed). Frames come from page.html (three.js, swiftshader).
const fs = require('fs'), cp = require('child_process'), path = require('path');
const SFX = require(path.join(__dirname, '..', 'sfx', 'sfx.js'));
const OUT = process.argv[2] || 'out.mp4', FPS = 30, SR = 44100, LEAD = 0.4, TAIL = 1.8;
const S = JSON.parse(fs.readFileSync(path.join(__dirname, process.env.SCRIPT || 'script.json')));
const segs = JSON.parse(fs.readFileSync(process.env.SEGS));
const vdur = +cp.execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 "${process.env.VOICE}"`).toString();
const D = vdur + LEAD + TAIL, N = Math.ceil(D * FPS);
const lines = S.lines.map((l, i) => ({ cap: l.cap, img: l.img, fx: l.fx || '', start: segs[i][0] + LEAD, end: segs[i][1] + LEAD }));
if (process.env.MODE === 'audio') {
  const raw = cp.execSync(`ffmpeg -v error -i "${process.env.VOICE}" -ac 1 -ar ${SR} -f s16le -`, { maxBuffer: 1 << 28 });
  const n = Math.ceil(D * SR), mix = new Float32Array(n), off = Math.round(LEAD * SR);
  for (let i = 0; i < raw.length / 2 && i + off < n; i++) mix[i + off] = raw.readInt16LE(i * 2) / 32768 * 1.0;
  // horror bed (code-made): low drone + slow heartbeat + clock ticks; CC0 sfx on key beats
  for (let i = 0; i < n; i++) { const t = i / SR, f = Math.min(1, t / 2, (D - t) / 1.5);
    const d = 0.05 * Math.sin(2 * Math.PI * 55 * t) * (0.6 + 0.4 * Math.sin(t * 0.37)) + 0.03 * Math.sin(2 * Math.PI * 58.3 * t) + 0.015 * Math.sin(2 * Math.PI * 110.7 * t + Math.sin(t * 3));
    mix[i] += d * f; }
  const beat = (t0, g) => { const s0 = Math.floor(t0 * SR); for (let i = 0; i < 0.18 * SR && s0 + i < n; i++) { const tt = i / SR; mix[s0 + i] += g * Math.exp(-tt * 28) * Math.sin(2 * Math.PI * (48 - tt * 60) * tt); } };
  for (let t = 2; t < D - 2; t += 1.05) { beat(t, 0.32); beat(t + 0.28, 0.2); }
  if (S.sfx) {   // per-story sound design: [lineIdx, category, variant, gain, offsetSec]
    lines.forEach((l, i) => SFX.place(mix, SR, Math.max(0, l.start - 0.25), 'whoosh', i, 0.16, 0.25));
    for (const [li, cat, v, gn, off] of S.sfx) if (lines[li]) SFX.place(mix, SR, Math.max(0, lines[li].start + (off || 0)), cat, v || 0, gn || 0.3, 0);
  } else {
  for (let t = 0.5; t < (lines[3] ? lines[3].start : D); t += 1) SFX.place(mix, SR, t, 'tick', 0, 0.08, 0);
  lines.forEach((l, i) => SFX.place(mix, SR, Math.max(0, l.start - 0.25), 'whoosh', i, 0.18, 0.25));
  if (lines[2]) [0.35, 0.6, 0.85].forEach((x, k) => SFX.place(mix, SR, lines[2].start + (lines[2].end - lines[2].start) * x, 'gong', 0, 0.22, 0));
  if (lines[3]) { SFX.place(mix, SR, lines[3].start, 'gong', 1, 0.45, 0); SFX.place(mix, SR, lines[3].start + 0.05, 'impact', 0, 0.4, 0); }
  if (lines[4]) SFX.place(mix, SR, lines[4].start, 'horror', 0, 0.3, 0);
  if (lines[5]) SFX.place(mix, SR, lines[5].start, 'ambience_wind', 0, 0.25, 0);
  if (lines[6]) SFX.place(mix, SR, lines[6].start + 1.5, 'thunder', 0, 0.35, 0);
  }
  let pk = 0; for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(mix[i])); const g = pk > 0.98 ? 0.98 / pk : 1, buf = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, mix[i] * g)) * 32767), i * 2);
  fs.writeFileSync('mix.raw', buf); cp.execSync(`ffmpeg -v error -y -f s16le -ar ${SR} -ac 1 -i mix.raw -af loudnorm=I=-14:TP=-1.5 -ar ${SR} mix.wav`); fs.unlinkSync('mix.raw');
  console.log(JSON.stringify({ D, N, lines })); process.exit(0);
}
(async () => {
  const { chromium } = require(process.env.PW || 'playwright');
  const srv = cp.spawn('node', [path.join(__dirname, 'serve.js')], { stdio: 'ignore' }); await new Promise((r) => setTimeout(r, 600));
  const br = await chromium.launch({ ...(process.env.PW_CHROME ? { executablePath: process.env.PW_CHROME } : {}), args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } }); pg.on('pageerror', (e) => console.log('ERR', e.message)); pg.on('console', (m) => m.type() === 'error' && console.log('CONSOLE', m.text()));
  await pg.goto('http://localhost:8765/page.html'); await pg.evaluate((c) => window.setup(c), { lines, D, imgs: S.imgs.map((x) => '/' + x), wm: process.env.WM || '© Studio Kiwtech' }); await pg.waitForFunction('window.ready');
  const F0 = +(process.env.F0 || 0), F1 = Math.min(N, +(process.env.F1 || N)), STEP = +(process.env.STEP || 1);
  const ff = cp.spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS / STEP), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(FPS), OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = F0; f < F1; f += STEP) { const d = await pg.evaluate((t) => window.frame(t), f / FPS); ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'));
    if ((f - F0) % 60 === 0) console.log('frame', f, '/', F1, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await br.close(); srv.kill(); console.log('done', OUT, ((Date.now() - t0) / 1000).toFixed(0) + 's');
})();
