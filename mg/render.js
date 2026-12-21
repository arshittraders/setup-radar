// node mg/render.js SPEC.json OUT.mp4 [stillsCSV]  → 1080x1920 30fps motion-graphics explainer (voice + own music + sfx)
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const [SPECF, OUT, STILLS] = process.argv.slice(2); const FPS = 30; const ROOT = path.resolve(__dirname, '..');
const spec = JSON.parse(fs.readFileSync(SPECF, 'utf8'));
const segs = JSON.parse(fs.readFileSync(path.join(ROOT, spec.segs), 'utf8'));
const LEAD = 0.25;   // voice starts after a beat
spec.scenes.forEach((s, i) => { const g = segs[i] || segs[segs.length - 1]; s.t0 = i === 0 ? 0 : g[0] + LEAD - 0.1; s.speak = (g[1] - g[0]) + (i === 0 ? LEAD : 0.1); });
spec.total = segs[segs.length - 1][1] + LEAD + 1.6;
(async () => {
  const br = await chromium.launch({ args: ['--allow-file-access-from-files'] }); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.join(__dirname, spec.page || 'page.html')); await pg.evaluate(() => document.fonts.ready);
  await pg.evaluate(async (L) => { for (const f of L) await document.fonts.load(f); }, spec.page === 'ui.html' ? ['76px R', '76px S', '76px B', '76px X'] : ['76px P', '76px A', '76px C', '76px I']);
  spec.scenes.forEach((x) => { for (const k of ['src', 'bgsrc']) if (x[k]) x[k] = 'file://' + path.join(ROOT, x[k]); });
  await pg.evaluate((u) => window.loadImgs(u), spec.scenes.flatMap((x) => [x.src, x.bgsrc]).filter(Boolean));
  await pg.evaluate((s) => window.setup(s), spec);
  if (STILLS) { const TS = STILLS.split(',').map(Number).sort((a, b) => a - b); let k = 0;
    for (let f = 0; k < TS.length; f += 2) { const t = f / FPS; const r = await pg.evaluate((tt) => window.draw(tt), t);
      if (t + 1e-6 >= TS[k]) { fs.writeFileSync(`${OUT}-${TS[k]}.jpg`, Buffer.from(r.img.split(',')[1], 'base64')); k++; } }
    await br.close(); console.log('stills ok'); return; }
  const vid = OUT + '.v.mp4'; const enc = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', vid], { stdio: ['pipe', 'inherit', 'inherit'] });
  const NF = Math.ceil(spec.total * FPS), ev = [];
  for (let f = 0; f < NF; f++) { const r = await pg.evaluate((t) => window.draw(t), f / FPS); ev.push(...r.ev);
    if (!enc.stdin.write(Buffer.from(r.img.split(',')[1], 'base64'))) await new Promise((x) => enc.stdin.once('drain', x)); }
  enc.stdin.end(); await new Promise((r) => enc.on('close', r)); await br.close();
  fs.writeFileSync(OUT + '.ev.json', JSON.stringify({ ev, total: spec.total, lead: LEAD, seed: spec.seed, voice: path.join(ROOT, spec.voice) }));
  execFileSync('python3', [path.join(__dirname, 'audio.py'), OUT], { stdio: 'inherit' }); console.log('done', OUT, spec.total.toFixed(1), 'ev', ev.length);
})();
