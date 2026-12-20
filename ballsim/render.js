// Render one Physics Royale video. usage: node ballsim/render.js <out.mp4> [format] [seed]
// formats: country (circle battle) · floors (neon towers race) · rings (break free) · breakout (brick ASMR) · hex (1 escape = 2 balls) · mix (random)
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const OUT = path.resolve(process.argv[2] || 'ball.mp4'), FPS = 30, SR = 44100; let SEED = Number(process.argv[4]) || 0;
const HM = process.env.HMODE ? { mode: Number(process.env.HMODE) } : {};
const FORMATS = ['country', 'floors', 'rings', 'breakout', 'hex', 'overflow', 'lastin', 'grow', 'takeover', 'plinko', 'race', 'quizgrid', 'quiztrack', 'quizmissing', 'quizflag', 'hypno', 'follow', 'oddone', 'wyr', 'lab', 'domino', 'spin', 'spotdiff', 'layers', 'ringcore', 'tipgrow', 'slice', 'glitch', 'biz', 'wave', 'spot', 'mandala'];
let FMT = process.argv[3] || 'country'; if (!FORMATS.includes(FMT)) FMT = FORMATS[Math.floor(Math.random() * FORMATS.length)];
const PAGE = FMT === 'country' ? 'sim.html' : FMT + '.html';

// ---------- channel signature music (all synthesized here, no samples, copyright-free) ----------
// Each channel gets a fixed "sound identity" from its name (tempo, key, chord loop, lead instrument, hook motif);
// every video varies the second half of each phrase + drum fills, so it is recognisable but never identical.
function hashStr(s) { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function music(a, N, brand, vseed) {
  const H = hashStr(brand || 'KIWTECH'), pick = (arr, k) => arr[(H >>> k) % arr.length];
  let vs = (vseed || 1) >>> 0; const vr = () => ((vs = (Math.imul(vs, 1103515245) + 12345) >>> 0) / 4294967296);
  const bpm = pick([120, 124, 126, 128, 122, 125], 3), beat = 60 / bpm, bar = beat * 4;
  const root = pick([57, 60, 62, 55, 59, 64, 53], 7);   // MIDI
  const MIN = [0, 2, 3, 5, 7, 8, 10], MAJ = [0, 2, 4, 5, 7, 9, 11];
  const prof = pick([{ sc: MIN, ch: [0, 5, 2, 6] }, { sc: MAJ, ch: [0, 4, 5, 3] }, { sc: MIN, ch: [0, 3, 5, 4] }, { sc: MAJ, ch: [5, 3, 0, 4] }, { sc: MIN, ch: [0, 6, 5, 6] }], 11);
  const lead = pick(['pluck', 'marimba', 'chip', 'bell'], 13), hats16 = ((H >>> 17) & 1) === 1;
  const motif = []; for (let i = 0; i < 8; i++) motif.push(((H >>> (i * 3 + 5)) % 7) + (i % 4 === 0 ? 0 : (((H >>> (i + 2)) & 1) ? 7 : 0)) * ((i % 3) ? 1 : 0));
  const mtf = (deg) => { const o = Math.floor(deg / 7), d = ((deg % 7) + 7) % 7; return root + 12 + prof.sc[d] + 12 * o; };
  const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);
  let ns = 7; const nz = () => ((ns = (Math.imul(ns, 16807) % 2147483647)) / 2147483647) * 2 - 1;
  const mel = new Float32Array(N), drm = new Float32Array(N);
  const putB = (B, t, len, fn) => { const s0 = Math.floor(t * SR), L = Math.floor(len * SR); for (let i = 0; i < L && s0 + i < N; i++) B[s0 + i] += fn(i / SR, i); };
  const put = (t, len, fn) => putB(mel, t, len, fn), putD = (t, len, fn) => putB(drm, t, len, fn);
  const duck = new Float32Array(N).fill(1);   // sidechain: music dips on each kick → pumping, energetic feel
  const kick = (t) => { putD(t, 0.28, (x) => 0.55 * Math.sin(2 * Math.PI * (48 + 90 * Math.exp(-x * 30)) * x) * Math.exp(-x * 11)); const s0 = Math.floor(t * SR); for (let i = 0; i < 0.22 * SR && s0 + i < N; i++) duck[s0 + i] = Math.min(duck[s0 + i], 0.45 + 0.55 * (i / (0.22 * SR))); };
  const hat = (t, v) => { let hp = 0, pr = 0; putD(t, 0.05, (x) => { const n = nz(); hp = 0.6 * (hp + n - pr); pr = n; return v * hp * Math.exp(-x * 90); }); };
  const clap = (t) => { let lp = 0; putD(t, 0.18, (x) => { lp += 0.45 * (nz() - lp); const e = Math.exp(-x * 22) * (x < 0.012 ? 0.6 : 1) + (x > 0.01 && x < 0.02 ? 0.5 : 0); return 0.2 * lp * e; }); };
  const pluck = (f, t, len, v) => { const P = Math.max(2, Math.round(SR / f)), buf = new Float32Array(P); for (let i = 0; i < P; i++) buf[i] = nz(); let k = 0; put(t, len, (x) => { const o = buf[k % P], nx = buf[(k + 1) % P]; buf[k % P] = 0.5 * (o + nx) * 0.996; k++; return v * o * Math.min(1, (len - x) * 20); }); };
  const tone = (f, t, len, v, kind) => put(t, len, (x) => { const env = Math.min(1, x * 200) * Math.exp(-x * (kind === 'marimba' ? 9 : kind === 'bell' ? 4 : 6)) * Math.min(1, (len - x) * 30);
    if (kind === 'marimba') return v * env * (Math.sin(2 * Math.PI * f * x) + 0.25 * Math.sin(2 * Math.PI * f * 4 * x) * Math.exp(-x * 30));
    if (kind === 'bell') return v * env * Math.sin(2 * Math.PI * f * x + 2.2 * Math.exp(-x * 5) * Math.sin(2 * Math.PI * f * 3.5 * x));
    const ph = (f * x) % 1; return v * env * 0.6 * ((ph < 0.5 ? 1 : -1) * 0.7 + (2 * ph - 1) * 0.3); });   // chip: soft square/saw
  const bass = (f, t, len) => { let lp = 0; put(t, len, (x) => { const ph = (f * x) % 1, raw = 0.6 * Math.sin(2 * Math.PI * f * x) + 0.4 * (2 * ph - 1); lp += 0.08 * (raw - lp); return 0.32 * lp * Math.min(1, x * 300) * Math.min(1, (len - x) * 40); }); };
  const padc = (fs, t, len) => put(t, len, (x) => { const e = Math.min(1, x / 0.15) * Math.min(1, (len - x) / 0.2); return 0.035 * e * fs.reduce((s, f) => s + Math.sin(2 * Math.PI * f * x) + 0.3 * Math.sin(2 * Math.PI * f * 2.003 * x), 0); });
  const bars = Math.ceil(N / SR / bar) + 1;
  for (let b = 0; b < bars; b++) { const t0 = b * bar, deg = prof.ch[b % 4], intro = b === 0, phrase = b % 4;
    const chordM = [0, 2, 4].map((k) => root - 12 + prof.sc[(deg + k) % 7] + 12 * Math.floor((deg + k) / 7));
    padc(chordM.map((m) => hz(m + 12)), t0, bar);
    for (let q = 0; q < 4; q++) { const tb = t0 + q * beat; if (!intro) { kick(tb); if (q % 2 === 1) clap(tb); }
      for (let h = 0; h < (hats16 ? 4 : 2); h++) { const th = tb + h * beat / (hats16 ? 4 : 2); if (intro && h % 2 === 0) continue; hat(th, h % 2 ? 0.09 : 0.05); }
      if (!intro) { bass(hz(chordM[0] - 12), tb + beat / 2, beat / 2 * 0.9); if (vr() < 0.3) bass(hz(chordM[0]), tb + beat * 0.75, beat / 4 * 0.9); } }
    // lead: signature motif on phrase bars 0 & 2, per-video variation on 1 & 3
    for (let st = 0; st < 8; st++) { const ts = t0 + st * beat / 2; let d;
      if (phrase % 2 === 0) d = motif[st] + (phrase === 2 && st >= 6 ? 2 : 0); else { if (vr() < 0.35) continue; d = deg + [0, 2, 4, 7][Math.floor(vr() * 4)]; }
      const f = hz(mtf(d)); if (lead === 'pluck') pluck(f, ts, 0.38, 0.22); else tone(f, ts, 0.3, lead === 'chip' ? 0.07 : 0.16, lead); }
    if (!intro && b % 8 === 7) for (let k = 0; k < 4; k++) clap(t0 + bar - beat + k * beat / 4);   // little fill every 8 bars
  }
  const B = new Float32Array(N); for (let i = 0; i < N; i++) B[i] = drm[i] + mel[i] * duck[i];   // only the melodic parts pump
  // master: fade in 0.3 s, fade out last 1.5 s, keep it a background bed (peak ≈ 0.35)
  let mx = 0; for (let i = 0; i < N; i++) mx = Math.max(mx, Math.abs(B[i])); const g = mx > 0 ? 0.35 / mx : 1;
  for (let i = 0; i < N; i++) { const t = i / SR, tl = (N - i) / SR; a[i] += B[i] * g * Math.min(1, t / 0.3) * Math.min(1, tl / 1.5); }
}
function synth(events, dur) {   // all sound made in code: ticks, thuds, pops, win fanfare, soft pad
  const N = Math.ceil(dur * SR), a = new Float32Array(N);
  const add = (t0, len, fn) => { const s = Math.floor(t0 * SR); for (let i = 0; i < len * SR && s + i < N; i++) a[s + i] += fn(i / SR); };
  let seed = 1; const rn = () => ((seed = (seed * 16807) % 2147483647) / 2147483647) * 2 - 1;
  // soft ambient pad (two detuned sines, very quiet)
  const MUSIC = FMT !== 'hypno' && FMT !== 'domino' && FMT !== 'slice' && process.env.MUSIC !== '0';
  if (MUSIC) music(a, N, process.env.BRAND || '', SEED); else if (FMT === 'slice') for (let i = 0; i < N; i++) { const t = i / SR; a[i] += 0.016 * Math.sin(2 * Math.PI * 130.8 * t) + 0.012 * Math.sin(2 * Math.PI * 196 * t + Math.sin(t * .3)) + 0.008 * Math.sin(2 * Math.PI * 261.6 * t) * (0.5 + 0.5 * Math.sin(t * .4)); }
  else if (process.env.DRONE !== '0' && FMT !== 'domino') for (let i = 0; i < N; i++) { const t = i / SR; a[i] += 0.025 * Math.sin(2 * Math.PI * 110 * t) * (0.6 + 0.4 * Math.sin(t * 0.5)) + 0.02 * Math.sin(2 * Math.PI * 164.8 * t); }
  let lastTick = -1;
  for (const e of events) {
    const t = e.f / FPS;
    if (e.k === 'pad' && MUSIC) continue;   // the music bed already carries the harmony
    if (e.k === 'pad') { const roots = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [196, 261.6, 329.6]][e.n % 4]; add(t, 4.4, (x) => { const env = Math.min(1, x / 1.2) * Math.min(1, (4.4 - x) / 1.2); return 0.07 * env * roots.reduce((s, f) => s + Math.sin(2 * Math.PI * f * x) + 0.3 * Math.sin(2 * Math.PI * f * 2 * x + Math.sin(x * 3)), 0) * (0.8 + 0.2 * Math.sin(x * 4)); }); continue; }
    if (e.k === 'chop') {   // slice: knife crunch + board thock; several cuts in one frame are spread across it
      const m = Math.min(e.n, 5), g = e.n > 1 ? 0.55 : 1; for (let j = 0; j < m; j++) { const tj = t + j / FPS / m; let lp = 0;
        add(tj, 0.07, (x) => { const w = rn(); lp += 0.35 * (w - lp); return 0.5 * g * (w - lp) * Math.exp(-x * 55); });
        add(tj + 0.03, 0.12, (x) => 0.5 * g * Math.sin(2 * Math.PI * (210 - 500 * x) * x) * Math.exp(-x * 38)); } continue; }
    if (e.k === 'crumble') { let s2 = 7 + Math.floor(t * 10); const u = () => ((s2 = (s2 * 16807) % 2147483647) / 2147483647);
      for (let k = 0; k < e.dens * e.len; k++) { const tk = t + u() * e.len, f = 1800 + u() * 4200, gg = 0.05 + u() * 0.1; add(tk, 0.02, (x) => gg * Math.sin(2 * Math.PI * f * x) * Math.exp(-x * 260) + gg * 0.6 * rn() * Math.exp(-x * 400)); }
      let lp = 0; add(t, e.len, (x) => { lp += 0.15 * (rn() - lp); return 0.16 * lp * Math.sin(Math.PI * Math.min(1, x / e.len)); }); continue; }
    if (e.k === 'chime') { const f = 880 * Math.pow(2, [0, 3, 5, 7, 10][e.n % 5] / 12); add(t, 1.6, (x) => 0.05 * Math.sin(2 * Math.PI * f * x) * Math.exp(-x * 2.2)); continue; }
    if (e.k === 'piano') {   // domino song: soft piano-like tone (additive partials, fast attack, long decay)
      const f = 440 * Math.pow(2, (e.m - 69) / 12), v = e.v || 0.22; add(t, 1.8, (x) => { const env = Math.min(1, x * 400) * Math.exp(-x * 2.6);
        return v * env * (Math.sin(2 * Math.PI * f * x) + 0.45 * Math.sin(4 * Math.PI * f * x) * Math.exp(-x * 3) + 0.2 * Math.sin(6 * Math.PI * f * x) * Math.exp(-x * 5) + 0.08 * Math.sin(8 * Math.PI * f * x) * Math.exp(-x * 8)); }); continue; }
    if (e.k === 'note') { const f = 523.25 * Math.pow(2, [0, 2, 4, 7, 9][e.n % 5] / 12 + Math.floor(e.n / 5) / 2); add(t, 0.5, (x) => 0.2 * (Math.sin(2 * Math.PI * f * x) + 0.3 * Math.sin(4 * Math.PI * f * x)) * Math.exp(-x * 7)); continue; }
    if (e.k === 'swoosh') { const L = 0.18 + 0.32 * (e.d || 1); let lp = 0; add(t, L, (x) => { lp += 0.18 * (rn() - lp); const env = Math.sin(Math.PI * Math.min(1, x / L)); return 0.22 * lp * env * env; }); continue; }
    if (e.k === 'hit' && e.soft) { add(t, 0.08, (x) => 0.2 * Math.sin(2 * Math.PI * 220 * x) * Math.exp(-x * 40)); continue; }
    if (e.k === 'tick') { if (t - lastTick < 0.035) continue; lastTick = t; const f = 900 * (e.p || 1); add(t, 0.06, (x) => 0.16 * Math.sin(2 * Math.PI * f * x) * Math.exp(-x * 70)); }
    else if (e.k === 'hit') add(t, 0.14, (x) => 0.35 * (Math.sin(2 * Math.PI * (140 - 300 * x) * x) * Math.exp(-x * 25) + 0.4 * rn() * Math.exp(-x * 60)));
    else if (e.k === 'pop') add(t, 0.5, (x) => 0.5 * (rn() * Math.exp(-x * 12) * 0.6 + Math.sin(2 * Math.PI * (300 + 500 * Math.exp(-x * 8)) * x) * Math.exp(-x * 9)));
    else if (e.k === 'win') [523.3, 659.3, 784, 1046.5].forEach((f, i) => add(t + 0.4 + i * 0.14, 0.9, (x) => 0.22 * Math.sin(2 * Math.PI * f * x) * Math.exp(-x * 3) * (1 + 0.3 * Math.sin(2 * Math.PI * 6 * x))));
  }
  let mx = 0; for (const v of a) mx = Math.max(mx, Math.abs(v)); let g = mx > 0.95 ? 0.95 / mx : 1;
  if (MUSIC) { let ss = 0; for (const v of a) ss += v * v; const rms = Math.sqrt(ss / N) || 1e-6; g = 0.2 / rms;   // ≈ -17 LUFS: lively but not loud
    for (let i = 0; i < N; i++) a[i] = Math.tanh(a[i] * g * 1.1) * 0.92; g = 1; }   // soft limiter keeps peaks clean
  const buf = Buffer.alloc(44 + N * 2);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 2, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 2, 28); buf.writeUInt16LE(2, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 2, 40);
  for (let i = 0; i < N; i++) buf.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(a[i] * g * 32767))), 44 + i * 2);
  return buf;
}

(async () => {
  const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] }); const pg = await br.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.join(__dirname, PAGE)); await pg.evaluate(([b, k]) => { window.BRAND = b; window.SKIN = k; }, [process.env.BRAND || '', Number(process.env.SKIN || 0)]); await pg.addScriptTag({ path: path.join(__dirname, 'theme.js') }); await pg.addScriptTag({ path: path.join(__dirname, 'kintext.js') }); if (process.env.LANGX === 'hi') await pg.addScriptTag({ path: path.join(__dirname, 'hinglish.js') });
  await pg.evaluate(async () => { if (window.FONTS) await window.FONTS; await document.fonts.ready; });
  if (FMT === 'biz') {   // business video: brand/cards/logo/photos from BIZ_FILE; images → data URLs (keeps the canvas exportable)
    const B = JSON.parse(fs.readFileSync(process.env.BIZ_FILE, 'utf8'));
    const toData = async (u) => { try { if (!u) return null; if (/^data:/.test(u)) return u; let buf, ct = 'image/jpeg';
      if (/^https?:/.test(u)) { const r = await fetch(u); if (!r.ok) return null; ct = r.headers.get('content-type') || ct; buf = Buffer.from(await r.arrayBuffer()); } else { buf = fs.readFileSync(u); if (/\.png$/i.test(u)) ct = 'image/png'; }
      return `data:${ct};base64,${buf.toString('base64')}`; } catch (e) { console.log('biz img', String(e).slice(0, 120)); return null; } };
    B.logo = await toData(B.logo); B.photos = (await Promise.all((B.photos || []).slice(0, 5).map(toData))).filter(Boolean); for (const sc of B.scenes || []) sc.img = await toData(sc.img);
    await pg.evaluate(async (b) => { await window.prepBiz(b); }, B);
  }
  const [D0, D1] = await pg.evaluate(() => window.DUR || [35, 55]);
  if (!SEED) for (let k = 0; k < 40; k++) {   // pick a seed whose video lasts D0-D1 s and ends properly (dry run, no drawing)
    const sd = 1 + Math.floor(Math.random() * 1e6); await pg.evaluate((s) => window.init(s), { seed: sd, n: 7, ...HM });
    const r = await pg.evaluate((max) => { let f = 0, r; for (; f < max; f++) { r = window.frame(true); if (r.done) break; } return { f, ok: r.ok !== false }; }, FPS * 80);
    const sec = r.f / FPS; console.log('try', sd, sec.toFixed(1), r.ok);
    if (sec >= D0 && sec <= D1 + 5 && (r.ok || k > 25)) { SEED = sd; break; } SEED = sd;
  }
  await pg.evaluate((s) => window.init(s), { seed: SEED, n: 7, ...HM });
  const vid = OUT.replace(/\.mp4$/, '.v.mp4');
  const enc = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', vid], { stdio: ['pipe', 'inherit', 'inherit'] });
  const events = []; let f = 0, HOOK_F = null;
  for (; f < FPS * 80; f++) {
    const r = await pg.evaluate(() => window.frame());
    events.push(...r.ev); if (HOOK_F === null && r.ph >= 3) HOOK_F = f;   // overflow: first frame of "STILL SPLITTING!" (the packed arena)
    const ok = enc.stdin.write(Buffer.from(r.img.split(',')[1], 'base64')); if (!ok) await new Promise((x) => enc.stdin.once('drain', x));
    if (r.done) break;
  }
  enc.stdin.end(); await new Promise((r) => enc.on('close', r)); await br.close();
  let dur = (f + 1) / FPS; const wav = OUT.replace(/\.mp4$/, '.wav'); fs.writeFileSync(wav, synth(events, dur));
  // OVERFLOW hook: open with a 2 s glimpse of the packed arena (looks like the maximum)… then cut back to 1 ball. The real ending goes way beyond it.
  if (FMT === 'overflow' && HOOK_F !== null && process.env.HOOK !== '0') {
    const tp = Math.max(0, HOOK_F / FPS + 0.4).toFixed(2), te = (Number(tp) + 2).toFixed(2), tmp = OUT.replace(/\.mp4$/, '.h.mp4'), tw = OUT.replace(/\.mp4$/, '.h.wav');
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-ss', tp, '-t', '2', '-i', vid, '-i', vid, '-ss', tp, '-t', '2', '-i', wav, '-i', wav, '-filter_complex',   // separate inputs → no huge frame buffering
      `[0:v]setpts=PTS-STARTPTS,fade=t=out:st=1.8:d=0.2:color=white[hv];[1:v]fade=t=in:st=0:d=0.25:color=white[mv];[hv][mv]concat=n=2:v=1:a=0[v];` +
      `[2:a]asetpts=PTS-STARTPTS,afade=t=out:st=1.7:d=0.3[ha];[ha][3:a]concat=n=2:v=0:a=1[a]`,
      '-map', '[v]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp, '-map', '[a]', tw]);
    fs.renameSync(tmp, vid); fs.renameSync(tw, wav); dur += 2; console.log('overflow hook from', tp);
  }
  // 2.6 s end card: freeze last frame, dim it, ask for a comment + follow (this is what turns viewers into followers)
  // ---------- channel look (owner 12 Dec: every channel its own identity) ----------
  // fixed per channel: font, accent colours, colour grade, brand badge, frame, end-card layout. STYLE env overrides.
  const FD = path.join(__dirname, 'fonts'), BR = String(process.env.BRAND || '').trim();
  const STYLES = [
    { n: 'neon', f: 'Anton-Regular.ttf', a: '0xff2d95', b: '0x2bd9ff', t: 'white', g: 'eq=contrast=1.05:saturation=1.15', vig: 0, fr: 0, pos: 'tl', end: 'box' },
    { n: 'ocean', f: 'Poppins-Bold.ttf', a: '0x00c2ff', b: '0xffffff', t: 'white', g: 'colorbalance=bs=0.06:bm=0.03,eq=saturation=1.05', vig: 0, fr: 1, pos: 'tr', end: 'center' },
    { n: 'sunset', f: 'ArchivoBlack-Regular.ttf', a: '0xff8a00', b: '0xffd23f', t: 'white', g: 'colorbalance=rs=0.06:bs=-0.04,eq=saturation=1.08', vig: 1, fr: 0, pos: 'tc', end: 'top' },
    { n: 'mint', f: 'FiraSans-Black.ttf', a: '0x19e3a0', b: '0xffffff', t: '0x08221a', g: 'eq=gamma=1.04:saturation=1.06', vig: 0, fr: 1, pos: 'tl', end: 'box' },
    { n: 'royal', f: 'ArchivoBlack-Regular.ttf', a: '0xffc531', b: '0xb98cff', t: '0x24083f', g: 'colorbalance=rs=0.03:bs=0.04,eq=contrast=1.06', vig: 1, fr: 0, pos: 'tr', end: 'center' },
    { n: 'comic', f: 'ComicRelief-Bold.ttf', a: '0xffe600', b: '0xff3b6b', t: 'black', g: 'eq=contrast=1.08:saturation=1.2', vig: 0, fr: 1, pos: 'tc', end: 'top' },
    { n: 'mono', f: 'Inter-Black.otf', a: '0xffffff', b: '0x8fd3ff', t: 'black', g: 'eq=saturation=0.92,colorbalance=bs=0.03', vig: 1, fr: 0, pos: 'tl', end: 'center' },
    { n: 'fire', f: 'Anton-Regular.ttf', a: '0xff3b30', b: '0xffb400', t: 'white', g: 'eq=contrast=1.1:saturation=1.1', vig: 1, fr: 1, pos: 'tr', end: 'box' }];
  const FIX = { 'CRAZY VISION': 0, 'SNAP FOCUS FLICK': 1, 'CHAKKAR HUB': 2, 'FRAME OF REFERENCE': 6, 'PHYSICS CRAFT GAMING': 3, 'PHYSICS ROYALE ARENA': 7, 'ZENVY BRAIN': 4, 'NINJA SLICER PRO': 5 };   // unique look per live channel
  const SI = process.env.STYLE !== undefined && process.env.STYLE !== '' ? Number(process.env.STYLE) % STYLES.length : (FIX[BR.toUpperCase()] ?? hashStr(BR) % STYLES.length), ST = STYLES[SI];
  const SF = path.join(FD, ST.f), esc = (x) => String(x).replace(/\\/g, '').replace(/'/g, '').replace(/:/g, '\\:').replace(/%/g, '');
  const bx = ST.pos === 'tl' ? 40 : ST.pos === 'tr' ? 'w-tw-40' : '(w-tw)/2';
  const badge = BR && FMT !== 'biz' ? (() => { const tx = esc(BR.toUpperCase()), fs2 = 34, bw = Math.round(tx.length * fs2 * 0.62 + 56), x0 = ST.pos === 'tl' ? 30 : ST.pos === 'tr' ? 1050 - bw : Math.round((1080 - bw) / 2);
    return `drawbox=x=${x0}:y=30:w=${bw}:h=62:color=${ST.a}@0.92:t=fill,drawtext=fontfile=${SF}:text='${tx}':fontsize=${fs2}:fontcolor=${ST.t}:x=${x0}+(${bw}-text_w)/2:y=30+(62-text_h)/2`; })() : '';
  const look = FMT === 'biz' ? '' : [ST.g, ST.vig ? 'vignette=angle=PI/5' : '', ST.fr ? `drawbox=x=0:y=0:w=iw:h=ih:color=${ST.a}@0.85:t=10` : '', badge].filter(Boolean).join(',');
  const END = 2.6, D = dur.toFixed(2), FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';
  const L = process.env.LANGX === 'hi' ? (FMT === 'country' ? ['APNA DESH COMMENT KARO', 'AGLI LADAI MEIN AAYEGA', 'FOLLOW KARO - ROZ NAYA MUKABLA'] : ['AAPKA GUESS SAHI THA?', 'COMMENT MEIN BATAO', 'FOLLOW KARO - ROZ NAYA MUKABLA']) : FMT === 'country' ? ['COMMENT YOUR COUNTRY', 'IT JOINS THE NEXT BATTLE', 'FOLLOW FOR TOMORROW'] : FMT === 'overflow' ? ['DID YOU GUESS THE NUMBER?', 'COMMENT YOUR GUESS', 'FOLLOW FOR PART 2'] : ['quizgrid', 'quiztrack', 'quizmissing', 'quizflag'].includes(FMT) ? ['DID YOU GET IT?', 'COMMENT YOUR ANSWER', 'FOLLOW FOR DAILY TESTS'] : FMT === 'wyr' ? ['WHICH ONES DID YOU PICK?', 'COMMENT YOUR A / B ANSWERS', 'FOLLOW FOR MORE'] : ['lastin', 'race', 'takeover', 'plinko'].includes(FMT) ? ['WAS IT YOUR PICK?', 'COMMENT YOUR PICK', 'FOLLOW FOR THE REMATCH'] : ['DID YOU GUESS RIGHT?', 'COMMENT YOUR PICK', 'FOLLOW FOR PART 2'];
  let ding = null; try { const LIB = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'sfx', 'library.json'), 'utf8')).filter((x) => x.cat === 'ding'); if (LIB.length) ding = path.join(__dirname, '..', LIB[SEED % LIB.length].file); } catch (e) {}
  const dt = (t, y, size, col) => `drawtext=fontfile=${SF}:text='${esc(t)}':fontsize=${size}:fontcolor=${col}:x=(w-text_w)/2:y=${y}:enable='gte(t,${D})'`;
  const Y0 = ST.end === 'top' ? 260 : ST.end === 'center' ? 760 : 1470, EC = '';
  const vf = `[0:v]${look ? look + ',' : ''}tpad=stop_mode=clone:stop_duration=${END},${EC}drawbox=x=0:y=${Y0}:w=iw:h=450:color=black@0.8:t=fill:enable='gte(t,${D})',drawbox=x=0:y=${Y0}:w=iw:h=8:color=${ST.a}@1:t=fill:enable='gte(t,${D})',${dt(L[0], Y0 + 40, 62, 'white')},${dt(L[1], Y0 + 125, 50, ST.b)},drawbox=x=110:y=${Y0 + 220}:w=860:h=125:color=${ST.a}@1:t=fill:enable='gte(t,${D})',${dt(L[2], Y0 + 254, Math.min(60, Math.floor(800 / (String(L[2]).length * 0.7))), ST.t)}[v]`;
  const af = ding ? `[1:a]apad=pad_dur=${END}[a1];[2:a]adelay=${Math.round(dur * 1000)}|${Math.round(dur * 1000)},volume=0.6[a2];[a1][a2]amix=inputs=2:duration=first:normalize=0[a]` : `[1:a]apad=pad_dur=${END}[a]`;
  const OWN_END = ['follow', 'oddone', 'glitch', 'spotdiff', 'layers', 'ringcore', 'tipgrow', 'slice', 'biz', 'spot', 'mandala'].includes(FMT) || process.env.ENDCARD === '0';   // ENDCARD=0: long episodes (no per-clip end card)   // these pages draw their own question/CTA ending
  try {
    if (OWN_END) throw new Error('own ending');
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', vid, '-i', wav, ...(ding ? ['-i', ding] : []), '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]', '-t', (dur + END).toFixed(2), '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '5500k', '-bufsize', '11M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT]);
  } catch (e) { if (!OWN_END) console.log('end card failed, styled mux', e.message);
    try { if (!look) throw new Error('no look');
      execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', vid, '-i', wav, '-vf', look, '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '5500k', '-bufsize', '11M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT]);
    } catch (e2) { if (look) console.log('look failed, plain mux', e2.message);
      execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', vid, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT]); } }
  fs.unlinkSync(vid); fs.unlinkSync(wav);
  console.log('done', OUT, 'style', ST.n, 'format', FMT, 'seed', SEED, 'sec', dur.toFixed(1), 'events', events.length);
})().catch((e) => { console.error(e); process.exit(1); });
