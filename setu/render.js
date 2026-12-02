// Ram Setu 3D reel. VOICE=voice.mp3 SEGS=segs.json [SCRIPT=script.json] [F0= F1=] node render.js out.mp4
// MODE=audio → only mix.wav (voice + CC0 sfx + code-made drone/flute bed). Frames come from page.html (three.js, swiftshader).
const fs = require('fs'), cp = require('child_process'), path = require('path');
const SFX = require(path.join(__dirname, '..', 'sfx', 'sfx.js'));
const OUT = process.argv[2] || 'out.mp4', FPS = 30, SR = 44100, LEAD = 0.4, TAIL = 1.8;
const S = JSON.parse(fs.readFileSync(path.join(__dirname, process.env.SCRIPT || 'script.json')));
const segs = JSON.parse(fs.readFileSync(process.env.SEGS));
const vdur = +cp.execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 "${process.env.VOICE}"`).toString();
const D = vdur + LEAD + TAIL, N = Math.ceil(D * FPS);
const lines = S.lines.map((l, i) => ({ cap: l.cap, start: segs[i][0] + LEAD, end: segs[i][1] + LEAD }));
if (process.env.MODE === 'audio') {
  const raw = cp.execSync(`ffmpeg -v error -i "${process.env.VOICE}" -ac 1 -ar ${SR} -f s16le -`, { maxBuffer: 1 << 28 });
  const n = Math.ceil(D * SR), mix = new Float32Array(n), off = Math.round(LEAD * SR);
  for (let i = 0; i < raw.length / 2 && i + off < n; i++) mix[i + off] = raw.readInt16LE(i * 2) / 32768 * 1.0;
  // devotional bed: tanpura-like drone (Sa–Pa) + soft bansuri phrases, all code-made (no copyrighted music)
  const hz = (m) => 440 * Math.pow(2, (m - 69) / 12), sa = 50;
  for (let i = 0; i < n; i++) { const t = i / SR, f = Math.min(1, t / 1.5, (D - t) / 1.5);
    let d = 0; [[sa, 0.05], [sa + 7, 0.035], [sa + 12, 0.03], [sa - 12, 0.04]].forEach(([m, g], k) => { const fr = hz(m), ph = 2 * Math.PI * fr * t; d += g * (Math.sin(ph) + 0.5 * Math.sin(2 * ph + k) + 0.25 * Math.sin(3 * ph)) * (0.7 + 0.3 * Math.sin(t * 0.7 + k * 1.7)); });
    mix[i] += d * 0.55 * f; }
  const raga = [62, 64, 67, 69, 71, 74, 76]; let t0 = 2.0, k = 0;
  while (t0 < D - 2) { const m = raga[(k * 3 + (k >> 1)) % raga.length] + 12, len = 0.6 + (k % 3) * 0.3, fr = hz(m), s0 = Math.floor(t0 * SR);
    for (let i = 0; i < len * SR && s0 + i < n; i++) { const tt = i / SR, env = Math.min(1, tt / 0.08) * Math.exp(-tt * 1.8), vib = Math.sin(2 * Math.PI * 5 * tt) * 0.004;
      mix[s0 + i] += 0.035 * env * Math.sin(2 * Math.PI * fr * (1 + vib) * tt + 0.3 * Math.sin(2 * Math.PI * fr * 2 * tt)); }
    t0 += len + (k % 4 === 3 ? 1.2 : 0.1); k++; }
  // sfx: whoosh per scene, splashes while building, cheer/ding at the end
  lines.forEach((l, i) => SFX.place(mix, SR, Math.max(0, l.start - 0.2), 'whoosh', i, 0.25, 0.25));
  for (let t = lines[2].start; t < lines[4].end; t += 0.9) SFX.place(mix, SR, t, 'pop', Math.floor(t), 0.12, 0);
  SFX.place(mix, SR, 0.1, 'gong', 0, 0.35, 0);
  for (let t = 0; t < D - 3; t += 8) SFX.place(mix, SR, t, 'ambience_ocean', 0, 0.12, 0);
  SFX.place(mix, SR, lines[1].start + 0.8, 'magic', 0, 0.3, 0);
  SFX.place(mix, SR, lines[lines.length - 1].start, 'crowd', 0, 0.35, 0);
  SFX.place(mix, SR, lines[lines.length - 1].start + 0.2, 'ding', 0, 0.3, 0);
  let pk = 0; for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(mix[i])); const g = pk > 0.98 ? 0.98 / pk : 1, buf = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, mix[i] * g)) * 32767), i * 2);
  fs.writeFileSync('mix.raw', buf); cp.execSync(`ffmpeg -v error -y -f s16le -ar ${SR} -ac 1 -i mix.raw -af loudnorm=I=-14:TP=-1.5 -ar ${SR} mix.wav`); fs.unlinkSync('mix.raw');
  console.log(JSON.stringify({ D, N, lines })); process.exit(0);
}
(async () => {
  const { chromium } = require('playwright');
  const srv = cp.spawn('node', [path.join(__dirname, 'serve.js')], { stdio: 'ignore' }); await new Promise((r) => setTimeout(r, 600));
  const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } }); pg.on('pageerror', (e) => console.log('ERR', e.message)); pg.on('console', (m) => m.type() === 'error' && console.log('CONSOLE', m.text()));
  await pg.goto('http://localhost:8765/page.html'); await pg.evaluate((c) => window.setup(c), { lines, D, wm: process.env.WM || '© Studio Kiwtech' }); await pg.waitForFunction('window.ready');
  const F0 = +(process.env.F0 || 0), F1 = Math.min(N, +(process.env.F1 || N)), STEP = +(process.env.STEP || 1);
  const ff = cp.spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS / STEP), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', String(FPS), OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let f = F0; f < F1; f += STEP) { const d = await pg.evaluate((t) => window.frame(t), f / FPS); ff.stdin.write(Buffer.from(d.split(',')[1], 'base64'));
    if ((f - F0) % 60 === 0) console.log('frame', f, '/', F1, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r)); await br.close(); srv.kill(); console.log('done', OUT, ((Date.now() - t0) / 1000).toFixed(0) + 's');
})();
