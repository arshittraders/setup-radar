// Story Studio worker (GitHub Actions): claim a queued job from Supabase, plan, voice, render, upload.
// env: OIDC_S (aud studio-worker → Supabase), OIDC_V (aud setup-radar-shorts → Vercel API), ESR (optional realesrgan binary)
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const { batchTts, pace } = require(path.join(__dirname, '..', 'cbtts', 'gm_batch.js'));
const FN = process.env.STUDIO_FN || 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
const API = process.env.SHORTS_API || 'https://setup-radar.vercel.app/api/shorts';
const job = path.resolve(process.argv[2] || 'sjob');

async function oidc(aud, fallback) {
  const u = process.env.ACTIONS_ID_TOKEN_REQUEST_URL, t = process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN;
  if (!u || !t) return fallback;
  const r = await fetch(u + '&audience=' + aud, { headers: { Authorization: 'bearer ' + t } }); const j = await r.json().catch(() => ({})); return j.value || fallback;
}
async function sup(body) {
  const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await oidc('studio-worker', process.env.OIDC_S) }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: 'bad json ' + r.status })); if (j.error) throw new Error('studio: ' + j.error); return j;
}
// 💰 OpenAI cost of the current job (USD), by step
let COST = { usd: 0, steps: {} };
async function api(body, tries = 3) {
  for (let i = 1; ; i++) {
    const r = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await oidc('setup-radar-shorts', process.env.OIDC_V) }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({ ok: false, error: 'bad json ' + r.status }));
    if (j.cost && j.cost.usd) { COST.usd += j.cost.usd; COST.steps[body.action] = (COST.steps[body.action] || 0) + j.cost.usd; }
    if (j.ok) return j;
    if (i >= tries) throw new Error('api: ' + JSON.stringify(j).slice(0, 300)); await new Promise(r => setTimeout(r, 5000 * i));
  }
}
// retry wrapper: long renders leave idle keep-alive sockets that the server closes
const _fetch = global.fetch;
global.fetch = async (u, o) => { let e; for (let i = 1; i <= 4; i++) { try { return await _fetch(u, o); } catch (x) { e = x; await new Promise(r => setTimeout(r, 1500 * i)); } } throw e; };
// FREE fallback when Gemini TTS is out (402 credits / 429 quota): edge-tts → same {pcm, mime} shape as Studio w_tts
let GM_DEAD = false;
const gmDeadErr = (j) => /\b402\b|prepayment|credits are depleted/i.test(JSON.stringify(j || ''));
function edgePcm(text, voice, rate = '-4%', pitch = '+0Hz') {
  const f = path.join(job, 'edge' + Math.random().toString(36).slice(2));
  for (let a = 0; a < 4; a++) {
    try {
      execFileSync('python3', ['-c', 'import sys,asyncio,edge_tts;asyncio.run(edge_tts.Communicate(sys.argv[1],sys.argv[2],rate=sys.argv[3],pitch=sys.argv[4]).save(sys.argv[5]))', text, voice, rate, pitch, f + '.mp3'], { stdio: 'ignore', timeout: 120000 });
      execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', f + '.mp3', '-f', 's16le', '-ac', '1', '-ar', '24000', f + '.pcm']);
      return { pcm: fs.readFileSync(f + '.pcm').toString('base64'), mime: 'audio/L16;rate=24000', edge: true };
    } catch (e) { console.log('edge retry', a, String(e).slice(0, 120)); execFileSync('sleep', [String(3 * (a + 1))]); }
  }
  return null;
}
const sh = (cmd, args) => {
  try { return execFileSync(cmd, args, { stdio: ['ignore', 'inherit', 'pipe'] }); }
  catch (e) {
    const err = String(e.stderr || '').trim(); if (err) console.error(err);
    throw new Error(path.basename(String(args[0] || cmd)) + ' fail: ' + (err.split('\n').slice(-4).join(' | ') || e.message).slice(0, 300));
  }
};

// ---------- AI story part: scenes → consistent cartoon images ----------
const STYLE = 'Polished 2D Indian cartoon animation still (like a high quality Hindi kids/teen animated web series): bold clean outlines, cel shading, rich cinematic colors, expressive big eyes and faces, detailed painted backgrounds, 16:9 widescreen composition. No text, no letters, no captions, no speech bubbles, no watermark, no borders.';
const MOODS = { horror: 'Eerie spooky atmosphere: moonlit night, deep blues and teal with warm lantern-orange highlights, fog, long shadows. Scary but not gory, suitable for all ages.', story: 'Warm, bright, friendly atmosphere with soft daylight or cozy lamp light.' };
async function putFile(u, file, ct) {
  let r, last = '';
  for (let i = 1; i <= 3; i++) {
    try { const fd = new FormData(); fd.append('cacheControl', '3600'); fd.append('', new Blob([fs.readFileSync(file)], { type: ct }), path.basename(file)); r = await fetch(u, { method: 'PUT', headers: { 'x-upsert': 'true' }, body: fd }); if (r.ok) return; last = r.status + ' ' + (await r.text()).slice(0, 200); } catch (e) { last = String(e.cause || e); }
    await new Promise(x => setTimeout(x, 3000 * i));
  }
  throw new Error('upload ' + last);
}
async function aiPart(J, CH, S) {
  const O = S.outline, mood = CH.mood === 'story' ? 'story' : 'horror';
  let plan = J.plan && J.plan.scenes && J.plan.segments && J.plan.segments.length ? J.plan : null;
  if (!plan) { plan = (await api({ action: 'aiscenes', outline: O, part_no: J.part_no || 1, mood, narrator: CH.voice || 'onyx' })).plan; plan.imgs = {}; await sup({ action: 'w_update', job_id: J.id, plan }); }
  const look = k => { const c = O.characters.find(x => x.key === k); return c ? `${c.key}: ${c.look}` : ''; };
  // character sheet (once per series)
  let ref = null;
  if (S.sheet_url) { const r = await fetch(S.sheet_url); if (r.ok) ref = Buffer.from(await r.arrayBuffer()).toString('base64'); }
  if (!ref) {
    const pr = `${STYLE} ${MOODS[mood]}\nCHARACTER REFERENCE SHEET: these ${O.characters.length} characters standing side by side, full body, front view, neutral pose, evenly spaced, plain soft light-grey background, same scale, clearly separated. Exactly these designs:\n${O.characters.map((c, i) => `${i + 1}. ${c.look}${c.ghost ? ' (a ghost/spirit: pale, glowing eyes, translucent edges)' : ''}`).join('\n')}`;
    const g = await api({ action: 'image', prompt: pr, quality: 'medium' }, 2); ref = g.b64; console.log('sheet via', g.model);
    fs.writeFileSync(path.join(job, 'sheet.jpg'), Buffer.from(ref, 'base64'));
    const u = await sup({ action: 'w_upload', job_id: J.id, names: ['sheet.jpg'] }); await putFile(u['sheet.jpg'].url, path.join(job, 'sheet.jpg'), 'image/jpeg');
    await sup({ action: 'w_series', series_id: S.id, sheet_path: u['sheet.jpg'].path });
  }
  // scene images (reuse saved ones on re-render), 3 at a time
  const todo = plan.scenes.filter(sc => !(plan.imgs || {})[sc.id]);
  for (const sc of plan.scenes.filter(sc => (plan.imgs || {})[sc.id])) { const r = await fetch(plan.imgs[sc.id]); if (r.ok) fs.writeFileSync(path.join(job, 'img', sc.id + '.png'), Buffer.from(await r.arrayBuffer())); else todo.push(sc); }
  let models = new Set();
  for (let i = 0; i < todo.length; i += 3) {
    await Promise.all(todo.slice(i, i + 3).map(async sc => {
      const chars = (sc.chars || []).map(look).filter(Boolean);
      const pr = `${STYLE} ${MOODS[mood]}\nWorld: ${O.world || ''}\n${chars.length ? 'The reference image is ONLY a character model sheet: copy the exact faces, hairstyles, outfits and colors of the characters, but do NOT copy its line-up pose, plain background or composition. Show ONLY these characters (nobody else from the sheet): ' + chars.join(' | ') : 'No people in this shot unless described.'}\nSCENE: ${sc.img}`;
      const g = await api({ action: 'image', prompt: pr, ref: chars.length ? ref : null }, 3); models.add(g.model);
      fs.writeFileSync(path.join(job, 'img', sc.id + '.png'), Buffer.from(g.b64, 'base64'));
    }));
  }
  if (todo.length) {
    console.log('images', todo.length, 'via', [...models].join(','));
    const u = await sup({ action: 'w_upload', job_id: J.id, names: todo.map(sc => sc.id + '.jpg') });
    plan.imgs = plan.imgs || {};
    for (const sc of todo) { await putFile(u[sc.id + '.jpg'].url, path.join(job, 'img', sc.id + '.png'), 'image/jpeg'); plan.imgs[sc.id] = u[sc.id + '.jpg'].pub; }
    await sup({ action: 'w_update', job_id: J.id, plan });
  }
  return plan;
}

// ---------- 😂 Golu & Bunty reel: Gemini TTS per line → toon renderer ----------
const TOON_V = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'toon', 'script.json'), 'utf8')).voices;
async function toonRender(J, plan) {
  const { makeTakes } = require(path.join(__dirname, '..', 'toon', 'takes.js'));
  const lines = plan.lines.filter(l => l.who === 'G' || l.who === 'B');
  let engine = 'gemini';
  // Tiklu Tashan (cast 'tt'): its own Gemini voices — never the Golu/Bunty F5 clone
  const TT_V = { G: { voice: 'Fenrir', style: "Speak in Hindi as Tiklu, a confident, show-off, swaggy 15-year-old Indian teenage boy (teen voice, not a child, not an adult). Cool, fast, full of attitude, like a desi teen influencer; same voice every line. Say exactly:" },
    B: { voice: 'Charon', style: "Speak in Hindi as Jugnu, a calm, deadpan, nerdy 15-year-old Indian teenage boy with glasses (teen voice). Dry, flat, sarcastic, slow and smart, a tiny pause before every punchline; same voice every line. Say exactly:" } };
  const V = plan.cast === 'tt' ? { ...TOON_V, ...TT_V } : TOON_V;
  const f5ok = plan.cast !== 'tt' || fs.existsSync(path.join(__dirname, 'voices', 'tiklu.wav'));   // Tiklu/Jugnu: clone their fixed reference voices once they exist
  if (process.env.F5_PY && f5ok) {   // final voices: IndicF5 clone of the approved Golu/Bunty lines (same voice every line, free)
    try { require(path.join(__dirname, '..', 'toon', 'f5.js')).f5Takes(lines, job, process.env.F5_PY, console.log, plan.cast === 'tt' ? 'tt' : 'gb'); engine = 'f5'; }
    catch (e) { console.log('f5 voices failed, Gemini fallback:', String(e.message || e).slice(0, 200)); }
  }
  if (engine !== 'f5') await makeTakes(lines, V, job, async (text, voice, style) => { const j = await sup({ action: 'w_tts', job_id: J.id, text, voice, style }); if (!j.pcm) throw new Error('no audio'); return j; });
  fs.writeFileSync(path.join(job, 'script.json'), JSON.stringify({ ...plan, engine, board: plan.board || String(plan.title || '').replace(/[^\u0900-\u097F\s!?]/g, '').trim() }));
  sh('node', [path.join(__dirname, '..', 'toon', 'render.js'), job, path.join(__dirname, '..', 'toon', 'fonts')]);
  const tt = Math.max(1, (lines.find(l => l.laugh) || {}).t || 2);
  sh('ffmpeg', ['-y', '-v', 'error', '-ss', '3', '-i', path.join(job, 'out.mp4'), '-frames:v', '1', '-q:v', '3', path.join(job, 'thumb.jpg')]);
}

// ---------- WhatsApp business video plan (13 Dec): 40–50 s voiced reel — free SDXL images + Gemini Hindi voice (edge-tts fallback) + ballsim/biz.html ----------
async function bizRender(J, plan) {
  const B = JSON.parse(JSON.stringify(plan.biz)), en = B.lang === 'en', fem = ['clinic', 'beauty', 'edu', 'retail'].includes(B.cat);
  // 1) images: client photos first, the rest free SDXL-Turbo
  const want = [];
  B.scenes.forEach((s, i) => { const ph = (B.photos || [])[i]; if (ph) s.img = ph; else { s.img = path.join(job, 'img', `s${i}.png`); want.push({ prompt: s.img_prompt || `${B.cat} business in India, warm light, photorealistic`, out: s.img, aspect: '9:16', seed: 101 + i * 7 }); } });
  if (want.length) { fs.writeFileSync(path.join(job, 'sd.json'), JSON.stringify(want)); try { if (!global.SD_OK) { sh('bash', [path.join(__dirname, '..', 'imggen', 'setup.sh')]); global.SD_OK = 1; } sh('python3', [path.join(__dirname, '..', 'imggen', 'sdxl.py'), path.join(job, 'sd.json')]); } catch (e) { console.log('sdxl failed', e.message); } }
  for (const s of B.scenes) if (!/^https?:/.test(s.img) && !fs.existsSync(s.img)) s.img = (B.photos || [])[0] || null;
  // 2) voice: one natural voice for the whole reel
  const voice = fem ? 'Kore' : 'Puck';
  const style = B.creator ? 'Speak like an engaging Hindi YouTube Shorts narrator — natural, expressive, matching the mood of the content (curious for facts, warm for stories, devotional for bhakti, playful for comedy), natural pauses, never robotic. Say exactly:' : en ? 'Speak in warm, natural Indian English like a real person from this business talking to a customer face to face — genuine, friendly, gently persuasive, natural pauses. Never robotic, never like an announcer. Say exactly:'
    : 'Speak in natural, warm, conversational Hindi like a real person from this business talking to a customer face to face — genuine, friendly, gently persuasive, with natural pauses and real feeling. Never robotic, never like a radio announcer. Say exactly:';
  const lines = [...B.scenes.map((s) => s.say), B.cta_say || B.cta];
  const W = async (text, v, st) => { await pace(); return sup({ action: 'w_tts', job_id: J.id, text, voice: v, style: st }); };
  let pre = []; if (!GM_DEAD) { try { pre = await batchTts(lines.map((t) => ({ text: t, voice, style })), W); } catch (e) { console.log('biz batch tts', String(e).slice(0, 150)); } }
  const lens = [];
  for (let i = 0; i < lines.length; i++) {
    let j = pre[i]; if (!j && !GM_DEAD) for (const st of [style, '']) { j = await W(lines[i], voice, st).catch((e) => ({ error: String(e) })); if (j && j.pcm) break; if (gmDeadErr(j)) { GM_DEAD = true; break; } await new Promise((r) => setTimeout(r, 4000)); }
    if (!j || !j.pcm) j = edgePcm(lines[i], en ? (fem ? 'en-IN-NeerjaNeural' : 'en-IN-PrabhatNeural') : (fem ? 'hi-IN-SwaraNeural' : 'hi-IN-MadhurNeural'), '+0%');
    if (!j || !j.pcm) throw new Error('biz voice failed line ' + i);
    fs.writeFileSync(path.join(job, `v${i}.pcm`), Buffer.from(j.pcm, 'base64'));
    sh('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String((/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1]), '-ac', '1', '-i', path.join(job, `v${i}.pcm`), '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', '-ar', '44100', path.join(job, `v${i}.wav`)]);
    lens.push(Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path.join(job, `v${i}.wav`)]).toString().trim()) || 2);
  }
  // 3) timing from the voice
  B.intro = 1.4; let t = B.intro; const offs = [];
  B.scenes.forEach((s, i) => { s.dur = Math.max(2.8, lens[i] + 0.5); offs.push(t + 0.2); t += s.dur; });
  offs.push(t + 0.35); B.outro = Math.max(3.2, lens[lens.length - 1] + 1.6);
  fs.writeFileSync(path.join(job, 'biz.json'), JSON.stringify(B)); process.env.BIZ_FILE = path.join(job, 'biz.json'); process.env.BRAND = String(B.brand || 'BUSINESS').toUpperCase(); process.env.SKIN = '0'; process.env.HMODE = ''; process.env.LANGX = '';
  const ins = [], fl = []; lines.forEach((_, i) => { ins.push('-i', path.join(job, `v${i}.wav`)); fl.push(`[${i}:a]adelay=${Math.round(offs[i] * 1000)}|${Math.round(offs[i] * 1000)}[d${i}]`); });
  sh('ffmpeg', ['-y', '-v', 'error', ...ins, '-filter_complex', fl.join(';') + ';' + lines.map((_, i) => `[d${i}]`).join('') + `amix=inputs=${lines.length}:normalize=0[a]`, '-map', '[a]', '-ac', '1', '-ar', '44100', path.join(job, 'voice.wav')]);
  // 4) picture + music, then voice on top (music ducked)
  sh('node', [path.join(__dirname, '..', 'ballsim', 'render.js'), path.join(job, 'pic.mp4'), 'biz', '7']);
  sh('ffmpeg', ['-y', '-v', 'error', '-i', path.join(job, 'pic.mp4'), '-i', path.join(job, 'voice.wav'), '-filter_complex', '[0:a]volume=0.22[m];[1:a]volume=1.0,apad[v];[m][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', path.join(job, 'out.mp4')]);
  sh('ffmpeg', ['-y', '-v', 'error', '-ss', String(B.intro + 1), '-i', path.join(job, 'out.mp4'), '-frames:v', '1', '-q:v', '3', path.join(job, 'thumb.jpg')]);
}

async function one() {
  const c = await sup({ action: 'w_claim', ...(process.env.KIND ? { kind: process.env.KIND } : {}) });
  if (!c.job) { console.log('no queued job'); return false; }
  const J = c.job, CH = c.channel || {}; COST = { usd: 0, steps: {} };
  console.log('job', J.id, J.title, J.kind || 'board');
  fs.rmSync(job, { recursive: true, force: true });
  try {
    fs.mkdirSync(path.join(job, 'img'), { recursive: true }); fs.mkdirSync(path.join(job, 'panels'), { recursive: true });
    let plan;
    if (J.kind === 'sim' || J.kind === 'horror' || J.kind === 'xr' || J.kind === 'biz') { plan = J.plan || {}; if (J.kind === 'biz' && !((plan.biz || {}).scenes || []).length) throw new Error('biz scenes missing'); if (J.kind === 'xr' && !(plan.script && (plan.voice_url || plan.free_voice))) throw new Error('xr: script/voice missing'); if (J.kind === 'horror' && !(plan.lines || []).length) throw new Error('horror script missing'); } else if (J.kind === 'toon') { plan = J.plan; if (!plan || !(plan.lines || []).length) throw new Error('toon script missing'); } else if (J.kind === 'ai') { if (!c.series) throw new Error('series missing'); plan = await aiPart(J, CH, c.series); } else {
    // 1) storyboard -> panels
    const b = await fetch(c.board_url); if (!b.ok) throw new Error('board download ' + b.status);
    fs.writeFileSync(path.join(job, 'board.png'), Buffer.from(await b.arrayBuffer()));
    sh('python3', [path.join(__dirname, 'crop.py'), path.join(job, 'board.png'), path.join(job, 'panels')]);
    const P = JSON.parse(fs.readFileSync(path.join(job, 'panels', 'panels.json'), 'utf8'));
    if (P.length < 3) throw new Error('image se panels nahi nikle (' + P.length + ') — saaf grid wali storyboard image daalo');
    // 2) plan (reuse saved plan on re-render)
    plan = J.plan && J.plan.segments && J.plan.segments.length ? J.plan : null;
    if (!plan) {
      const panels = P.map(p => { const t = path.join(job, 'panels', p.id + '.jpg'); execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', path.join(job, 'panels', p.id + '.png'), '-vf', 'scale=384:-2', '-q:v', '5', t]); return { id: p.id, b64: fs.readFileSync(t).toString('base64') }; });
      plan = (await api({ action: 'plan', story: J.story_text, title: J.title, part: J.part, mood: CH.mood || 'horror', narrator: CH.voice || 'onyx', panels })).plan;
      await sup({ action: 'w_update', job_id: J.id, plan });
    }
    // 3) enhance chosen panels
    const used = new Set([...(plan.hook ? [plan.hook.panel] : []), ...plan.segments.map(g => g.panel)]);
    for (const id of used) {
      const src = path.join(job, 'panels', id + '.png'), dst = path.join(job, 'img', id + '.png');
      let ok = false;
      if (process.env.ESR && fs.existsSync(process.env.ESR)) { try { execFileSync(process.env.ESR, ['-i', src, '-o', dst, '-n', 'realesr-animevideov3', '-s', '4'], { cwd: path.dirname(process.env.ESR), stdio: 'ignore', timeout: 300000 }); ok = fs.existsSync(dst); } catch (_) { } }
      if (!ok) execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', src, '-vf', 'scale=iw*4:ih*4:flags=lanczos,unsharp=5:5:0.8', dst]);
    }
    }
    if (J.kind === 'biz') await bizRender(J, plan); else
    if (J.kind === 'sim') {   // Physics Royale: pure code video (free) — a fresh battle every time
      process.env.BRAND = String(CH.name || plan.brand || 'PHYSICS ROYALE ARENA').toUpperCase(); process.env.SKIN = String(plan.skin || 0); process.env.HMODE = plan.hmode != null ? String(plan.hmode) : ''; process.env.LANGX = plan.lang || ''; if (plan.biz) { fs.writeFileSync(path.join(job, 'biz.json'), JSON.stringify(plan.biz)); process.env.BIZ_FILE = path.join(job, 'biz.json'); } else delete process.env.BIZ_FILE;   // watermark = this channel's own name
      sh('node', [path.join(__dirname, '..', 'ballsim', 'render.js'), path.join(job, 'out.mp4'), plan.format || 'country']);
      sh('ffmpeg', ['-y', '-v', 'error', '-ss', '6', '-i', path.join(job, 'out.mp4'), '-frames:v', '1', '-q:v', '3', path.join(job, 'thumb.jpg')]);
    } else if (J.kind === 'horror') {   // free code-drawn horror: Gemini voice per line, scenes drawn in horror2/
      const HV = { N: { voice: 'Charon', style: 'Speak in Hindi as a deep, slow, suspenseful horror-story narrator. Low voice, dramatic pauses, building dread. Say exactly:' },
        F: { voice: 'Kore', style: 'Speak in Hindi as a scared young Indian woman, trembling, breathy, frightened. Say exactly:' },
        M: { voice: 'Puck', style: 'Speak in Hindi as a nervous young Indian man, tense and scared. Say exactly:' },
        G: { voice: 'Leda', style: 'Speak in Hindi as a ghost: very slow, cold, eerie whisper, drawn-out words. Say exactly:' } };
      const W = async (text, voice, style) => { await pace(); return sup({ action: 'w_tts', job_id: J.id, text, voice, style }); };
      const pre = await batchTts(plan.lines.map((l) => ({ text: l.text, voice: (HV[l.who] || HV.N).voice, style: (HV[l.who] || HV.N).style })), W);   // 1 Gemini request per voice (Tier 1: 100/day)
      for (let i = 0; i < plan.lines.length; i++) { const l = plan.lines[i], v = HV[l.who] || HV.N;
        let j = pre[i]; if (!j && !GM_DEAD) { const tries = [[v.voice, v.style], [v.voice, ''], ['Charon', HV.N.style], ['Charon', '']];   // Gemini sometimes refuses a styled scary line → retry plainer
        for (let k = 0; k < tries.length; k++) { j = await W(l.text, tries[k][0], tries[k][1]).catch((e) => ({ error: String(e) })); if (j && j.pcm) break; if (gmDeadErr(j)) { GM_DEAD = true; break; } await new Promise((r) => setTimeout(r, 4000)); } }
        if (!j || !j.pcm) { const EV = { N: ['hi-IN-MadhurNeural', '-12%', '-6Hz'], F: ['hi-IN-SwaraNeural', '-4%', '+0Hz'], M: ['hi-IN-MadhurNeural', '-2%', '+4Hz'], G: ['hi-IN-SwaraNeural', '-22%', '-10Hz'] }[l.who] || ['hi-IN-MadhurNeural', '-12%', '-6Hz'];
          const e = edgePcm(l.text, ...EV); if (e) { j = e; console.log('horror line', i, 'edge-tts fallback'); } }
        if (!j || !j.pcm) throw new Error('horror voice: ' + JSON.stringify(j).slice(0, 200));
        fs.writeFileSync(path.join(job, `a${i}.pcm`), Buffer.from(j.pcm, 'base64'));
        sh('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String((/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1]), '-ac', '1', '-i', path.join(job, `a${i}.pcm`), path.join(job, `a${i}.wav`)]); }
      if ((plan.imgs || []).length) {   // 22 Dec: per-video free SDXL cartoon-horror images (Khauf Daastaan) instead of the 12 code-drawn scenes
        fs.mkdirSync(path.join(job, 'img'), { recursive: true }); const seed = 1000 + Math.floor(Math.random() * 9e5);
        const want = plan.imgs.map((pr, k) => ({ prompt: pr, out: path.join(job, 'img', `h${k}.png`), aspect: '9:16', steps: 4, seed: seed + k * 13 }));
        fs.writeFileSync(path.join(job, 'sd.json'), JSON.stringify(want));
        try { if (!global.SD_OK) { sh('bash', [path.join(__dirname, '..', 'imggen', 'setup.sh')]); global.SD_OK = 1; } sh('python3', [path.join(__dirname, '..', 'imggen', 'sdxl.py'), path.join(job, 'sd.json')]); } catch (e) { console.log('horror sdxl failed', e.message); }
        plan.img_files = want.map((w) => (fs.existsSync(w.out) ? w.out : null));
        if (plan.img_files.filter(Boolean).length < Math.ceil(want.length / 2)) { console.log('horror imgs missing → code scenes'); delete plan.img_files; } }
      fs.writeFileSync(path.join(job, 'story.json'), JSON.stringify(plan));
      sh('node', [path.join(__dirname, '..', 'horror2', 'render.js'), job]);
    } else if (J.kind === 'xr') {   // Explainer Reel (xr/build.mjs, HyperFrames): given voice mp3 + exact word timings (ElevenLabs alignment)
      const R = path.join(__dirname, '..'), S = { ...plan.script, handle: plan.handle || plan.script.handle }; let W = plan.words || [];
      let freeSegs = null;
      if (plan.voice_url) fs.writeFileSync(path.join(job, 'voice.mp3'), Buffer.from(await (await fetch(plan.voice_url)).arrayBuffer()));
      if (plan.voice_url && !W.length && !(plan.segs && plan.segs.length === S.lines.length)) {   // 22 Dec: owner-sent audio (reel client, no EL alignment) → Whisper word times
        sh('ffmpeg', ['-y', '-v', 'error', '-i', path.join(job, 'voice.mp3'), '-ac', '1', '-ar', '44100', path.join(job, 'voice_al.wav')]);
        sh('ffmpeg', ['-y', '-v', 'error', '-i', path.join(job, 'voice_al.wav'), '-c:a', 'libmp3lame', '-q:a', '2', path.join(job, 'voice.mp3')]);   // WhatsApp ogg/m4a → real mp3
        const CAP = require('../shorts/captions'); W = (await CAP.wordTimes(path.join(job, 'voice_al.wav'), S.lines.map((l) => l.text).join(' '))).map((x) => ({ start: +x.s.toFixed(3), end: +x.e.toFixed(3), word: x.w })); }
      else if (!plan.voice_url) {   // free voice: Gemini TTS per line (Studio w_tts)  [23 Dec fix: was a bare else → client/EL voice got replaced by Gemini] → trimmed wavs + 0.4 s gaps; segs come from exact durations
        const parts = [], dur = (f) => +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString().trim();
        let t = 0; freeSegs = [];
        const W = async (text, voice, style) => { await pace(); return sup({ action: 'w_tts', job_id: J.id, text, voice, style }); };
        const pre = await batchTts(S.lines.map((l) => ({ text: l.sp || l.text, voice: plan.voice || 'Puck', style: plan.voice_style || '' })), W);   // whole script in 1 request
        for (let i = 0; i < S.lines.length; i++) {
          const txt = S.lines[i].sp || S.lines[i].text; let j = pre[i];
          const tries = [[plan.voice || 'Puck', plan.voice_style || ''], [plan.voice || 'Puck', ''], ['Charon', ''], ['Kore', '']];   // Gemini sometimes returns no audio for a line → plainer retry
          if (!j && !GM_DEAD) for (let k = 0; k < tries.length; k++) { j = await W(txt, tries[k][0], tries[k][1]).catch((e) => ({ error: String(e) })); if (j && j.pcm) break; if (gmDeadErr(j)) { GM_DEAD = true; break; } await new Promise((r) => setTimeout(r, 5000)); }
          if (!j || !j.pcm) { const hi = /[\u0900-\u097F]/.test(txt); const e = edgePcm(txt, hi ? 'hi-IN-MadhurNeural' : 'en-IN-PrabhatNeural', '+6%'); if (e) { j = e; console.log('xr line', i, 'edge-tts fallback'); } }
          if (!j || !j.pcm) throw new Error('xr voice: ' + JSON.stringify(j).slice(0, 200));
          const pcm = path.join(job, `v${i}.pcm`), wav = path.join(job, `v${i}.wav`); fs.writeFileSync(pcm, Buffer.from(j.pcm, 'base64'));
          sh('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String((/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1]), '-ac', '1', '-i', pcm, '-af', `silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse${plan.tempo ? ',atempo=' + plan.tempo : ''},apad=pad_dur=0.4`, '-ar', '44100', wav]);
          const d = dur(wav); freeSegs.push([+t.toFixed(2), +(t + d - 0.4).toFixed(2)]); t += d; parts.push(wav);
        }
        fs.writeFileSync(path.join(job, 'vl.txt'), parts.map((f) => `file '${f}'`).join('\n'));
        sh('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(job, 'vl.txt'), '-c:a', 'libmp3lame', '-q:a', '2', path.join(job, 'voice.mp3')]);
      }
      // line windows from the word list (TTS text = line texts joined by blank lines, so word order == line token order)
      let k = 0; const segs = freeSegs || (plan.segs && plan.segs.length === S.lines.length ? plan.segs : null) || S.lines.map((l) => { const n = String(l.text).split(/\s+/).filter(Boolean).length; const a = W[Math.min(k, W.length - 1)], b = W[Math.min(k + n - 1, W.length - 1)]; k += n; return [+(a ? a.start : 0).toFixed(2), +(b ? b.end : 0).toFixed(2)]; });
      if (!W.length && !freeSegs && !(plan.segs && plan.segs.length === S.lines.length)) throw new Error('xr: no word timings');
      const xrImgs = [];   // 23 Dec: per-scene illustrations (reel clients) — Gemini image (w_img), free SDXL fallback
      if ((plan.imgs || []).some(Boolean)) {
        const sdNeed = [];
        for (let i = 0; i < S.lines.length; i++) { const pr = plan.imgs[i]; if (!pr) continue; const out = path.join(job, `xi${i}.png`);
          try { await pace(); const r = await sup({ action: 'w_img', job_id: J.id, prompt: pr, aspect: '1:1' }); if (r && r.url) { fs.writeFileSync(out, Buffer.from(await (await fetch(r.url)).arrayBuffer())); xrImgs[i] = out; continue; } console.log('xr img', i, JSON.stringify(r).slice(0, 160)); } catch (e) { console.log('xr img err', i, e.message); }
          sdNeed.push({ prompt: pr, out, aspect: '1:1', steps: 4, seed: 4242 + i * 7 }); }
        if (sdNeed.length) { try { if (!global.SD_OK) { sh('bash', [path.join(R, 'imggen', 'setup.sh')]); global.SD_OK = 1; } fs.writeFileSync(path.join(job, 'xsd.json'), JSON.stringify(sdNeed)); sh('python3', [path.join(R, 'imggen', 'sdxl.py'), path.join(job, 'xsd.json')]); } catch (e) { console.log('xr sdxl', e.message); }
          for (const x of sdNeed) if (fs.existsSync(x.out)) xrImgs[S.lines.findIndex((_, k) => path.join(job, `xi${k}.png`) === x.out)] = x.out; }
        S.lines.forEach((l, i) => { if (xrImgs[i]) l.img = `assets/xi${i}.png`; else delete l.img; });
      }
      for (const [f, v] of [['script.json', S], ['segs.json', segs], ['words.json', W]]) fs.writeFileSync(path.join(job, f), JSON.stringify(v));
      const P = (f) => path.join(job, f);
      sh('python3', [path.join(R, 'graphic', 'mix.py'), P('voice.mp3'), P('sfx.json'), P('mix.wav'), P('amp.json')]);
      sh('node', [path.join(R, 'xr', 'build.mjs'), P('script.json'), P('segs.json'), P('words.json'), P('amp.json'), P('proj'), String(plan.seed || 7)]);
      fs.copyFileSync(P('proj/sfx.json'), P('sfx.json'));
      sh('python3', [path.join(R, 'graphic', 'mix.py'), P('voice.mp3'), P('sfx.json'), P('mix.wav'), P('amp.json')]);
      fs.mkdirSync(P('proj/assets'), { recursive: true }); fs.copyFileSync(P('mix.wav'), P('proj/assets/mix.wav'));
      xrImgs.forEach((f, i) => { if (f) fs.copyFileSync(f, P(`proj/assets/xi${i}.png`)); });
      execFileSync('npx', ['-y', 'hyperframes@latest', 'render', '--quality', 'delivery', '-o', P('out.mp4')], { cwd: P('proj'), stdio: ['ignore', 'inherit', 'inherit'], timeout: 30 * 60e3, env: { ...process.env, HYPERFRAMES_NO_TELEMETRY: '1', DO_NOT_TRACK: '1', HYPERFRAMES_NO_UPDATE_CHECK: '1' } });
      sh('ffmpeg', ['-y', '-v', 'error', '-ss', '7.5', '-i', P('out.mp4'), '-frames:v', '1', '-q:v', '3', P('thumb.jpg')]);
    } else if (J.kind === 'toon') await toonRender(J, plan); else {
    // 4) voices — young female characters use the fixed free Indic voice (IndicF5), rest OpenAI
    const vOf = g => plan.voices[g.who] || plan.voices.N;
    const f5 = plan.segments.map((g, i) => ({ i, text: g.text, v: vOf(g) })).filter(x => x.v.engine === 'f5' || x.v.style === 'char_f');
    if (f5.length && process.env.F5_PY) {
      try {
        fs.writeFileSync(path.join(job, 'f5.json'), JSON.stringify(f5.map(({ i, text }) => ({ i, text }))));
        execFileSync(process.env.F5_PY, [path.join(__dirname, 'tts_f5.py'), path.join(job, 'f5.json'), job], { stdio: 'inherit', timeout: 40 * 60e3 });
        for (const x of f5) { const w = path.join(job, `a${x.i}.wav`); if (fs.existsSync(w)) { sh('ffmpeg', ['-y', '-v', 'error', '-i', w, '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '160k', path.join(job, `a${x.i}.mp3`)]); x.done = true; } }
      } catch (e) { console.log('f5 failed → OpenAI fallback:', String(e.message || e).slice(0, 200)); }
    }
    for (let i = 0; i < plan.segments.length; i++) {
      if (fs.existsSync(path.join(job, `a${i}.mp3`))) continue;
      const g = plan.segments[i], v = vOf(g);
      fs.writeFileSync(path.join(job, `a${i}.mp3`), Buffer.from((await api({ action: 'tts', text: g.text, voice: v.voice, style: v.style })).mp3, 'base64'));
    }
    // 5) render
    fs.writeFileSync(path.join(job, 'story.json'), JSON.stringify(plan));
    const cf = path.join(job, 'cost-align.txt'); try { fs.unlinkSync(cf); } catch (_) { }
    process.env.COST_FILE = cf; sh('node', [path.join(__dirname, '..', 'story', 'render.js'), job]);
    try { const a = fs.readFileSync(cf, 'utf8').split('\n').filter(Boolean).reduce((x, y) => x + Number(y), 0); COST.usd += a; COST.steps.align = (COST.steps.align || 0) + a; } catch (_) { }
    }
    // 6) shrink before upload (less Supabase storage + egress): >18 MB → re-encode ~3 Mbps (still sharp 1080p for Shorts/Reels)
    try { const f = path.join(job, 'out.mp4'), mb = fs.statSync(f).size / 1e6;
      if (mb > 18) { const t = path.join(job, 'small.mp4'); sh('ffmpeg', ['-y', '-v', 'error', '-i', f, '-c:v', 'libx264', '-preset', 'medium', '-crf', '24', '-maxrate', '3M', '-bufsize', '6M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', t]);
        const m2 = fs.statSync(t).size / 1e6; if (m2 < mb) { fs.renameSync(t, f); console.log('shrunk', mb.toFixed(1), '→', m2.toFixed(1), 'MB'); } } } catch (e) { console.log('shrink skipped', e.message); }
    // 6b) upload + done
    const u = await sup({ action: 'w_upload', job_id: J.id });
    for (const [k, f, ct] of [['video', 'out.mp4', 'video/mp4'], ['thumb', 'thumb.jpg', 'image/jpeg']]) {
      console.log('upload to', new URL(u[k].url).host, new URL(u[k].url).pathname.slice(0, 60));
      let r, last = '';
      for (let i = 1; i <= 3; i++) {
        try {
          const fd = new FormData(); fd.append('cacheControl', '3600'); fd.append('', new Blob([fs.readFileSync(path.join(job, f))], { type: ct }), f);
          r = await fetch(u[k].url, { method: 'PUT', headers: { 'x-upsert': 'true' }, body: fd });
          if (r.ok) break; last = r.status + ' ' + (await r.text()).slice(0, 200);
        } catch (e) { last = String(e.cause || e); }
        await new Promise(x => setTimeout(x, 3000 * i));
      }
      if (!r || !r.ok) throw new Error('upload ' + k + ' ' + last);
    }
    const dur = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path.join(job, 'out.mp4')]).toString().trim());
    console.log('cost $', COST.usd.toFixed(4), JSON.stringify(COST.steps));
    await sup({ action: 'w_done', job_id: J.id, video_path: u.video.path, thumb_path: u.thumb.path, duration: dur, cost: COST });
    console.log('done', J.id);
  } catch (e) {
    console.error(e);
    await sup({ action: 'w_fail', job_id: J.id, error: String(e.message || e).slice(0, 500), cost: COST }).catch(() => { });
    process.exitCode = 1;
  }
  return true;
}
// Agam News watchdog (5 Dec): GitHub schedules of news-daily.yml fire hours late / not at all → this always-on worker
// dispatches it between 06:00 and 09:30 IST if no news-daily run exists yet today (claim() makes extra runs no-ops).
let newsChk = 0;
async function newsKick() {
  const tk = process.env.GH_TOKEN, repo = process.env.GITHUB_REPOSITORY; if (!tk || !repo) return;
  if (Date.now() - newsChk < 10 * 60e3) return; newsChk = Date.now();
  const ist = new Date(Date.now() + 5.5 * 3600e3), m = ist.getUTCHours() * 60 + ist.getUTCMinutes();
  if (m < 360 || m > 570) return;
  const H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
  try {
    const day = new Date(Date.now() + 5.5 * 3600e3); day.setUTCHours(0, 0, 0, 0); const since = new Date(day.getTime() - 5.5 * 3600e3 + 15 * 60e3).toISOString();
    const r = await (await fetch(`https://api.github.com/repos/${repo}/actions/workflows/news-daily.yml/runs?per_page=10&created=%3E${since}`, { headers: H })).json();
    const ok = (r.workflow_runs || []).some((x) => x.status !== 'completed' || x.conclusion === 'success');
    if (ok) return;
    const d = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/news-daily.yml/dispatches`, { method: 'POST', headers: H, body: JSON.stringify({ ref: 'main' }) });
    console.log('news-daily kicked', d.status);
  } catch (e) { console.error('newsKick', e); }
}
// Aarav Jaiswal Trader watchdog (14 Dec): ajt-daily.yml schedules fire hours late (13 Dec 19:00 missed) → if a mkt job
// is queued and no ajt-daily run started in the last 40 min, dispatch it (concurrency group + claim make extras no-ops).
let mktChk = 0;
async function mktKick() {
  const tk = process.env.GH_TOKEN, repo = process.env.GITHUB_REPOSITORY; if (!tk || !repo) return;
  if (Date.now() - mktChk < 10 * 60e3) return; mktChk = Date.now();
  const H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
  try {
    const p = await sup({ action: 'w_peek', kind: 'mkt' }); if (!p.queued) return;
    const since = new Date(Date.now() - 40 * 60e3).toISOString();
    const r = await (await fetch(`https://api.github.com/repos/${repo}/actions/workflows/ajt-daily.yml/runs?per_page=5&created=%3E${since}`, { headers: H })).json();
    if ((r.workflow_runs || []).length) return;
    const d = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/ajt-daily.yml/dispatches`, { method: 'POST', headers: H, body: JSON.stringify({ ref: 'main' }) });
    console.log('ajt-daily kicked', d.status);
  } catch (e) { console.error('mktKick', e); }
}
// Fact Sutra watchdog (18 Dec): facts-daily.yml schedules fire 2-6 h late → same trick for queued "fact" jobs
// (concurrency group + claim make extra runs no-ops; never kicks while a run is queued/in progress).
let factChk = 0;
async function factKick() {
  const tk = process.env.GH_TOKEN, repo = process.env.GITHUB_REPOSITORY; if (!tk || !repo) return;
  if (Date.now() - factChk < 10 * 60e3) return; factChk = Date.now();
  const H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
  try {
    const p = await sup({ action: 'w_peek', kind: 'fact' }); if (!p.queued) return;
    const r = await (await fetch(`https://api.github.com/repos/${repo}/actions/workflows/facts-daily.yml/runs?per_page=5`, { headers: H })).json();
    if ((r.workflow_runs || []).some((x) => x.status !== 'completed' || Date.now() - new Date(x.created_at) < 40 * 60e3)) return;
    const d = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/facts-daily.yml/dispatches`, { method: 'POST', headers: H, body: JSON.stringify({ ref: 'main' }) });
    console.log('facts-daily kicked', d.status);
  } catch (e) { console.error('factKick', e); }
}
// Amazon free audit (28 Dec): queued amz_audits rows → dispatch amz-audit.yml (Playwright + PDF). Checked every 2 min.
let amzChk = 0;
async function amzKick() {
  const tk = process.env.GH_TOKEN, repo = process.env.GITHUB_REPOSITORY; if (!tk || !repo) return;
  if (Date.now() - amzChk < 2 * 60e3) return; amzChk = Date.now();
  const H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
  try {
    const p = await sup({ action: 'w_amz_peek' }); if (!p.queued) return;
    const r = await (await fetch(`https://api.github.com/repos/${repo}/actions/workflows/amz-audit.yml/runs?per_page=3`, { headers: H })).json();
    if ((r.workflow_runs || []).some((x) => x.status !== 'completed')) return;
    const d = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/amz-audit.yml/dispatches`, { method: 'POST', headers: H, body: JSON.stringify({ ref: 'main' }) });
    console.log('amz-audit kicked', d.status);
  } catch (e) { console.error('amzKick', e); }
}
// Caption Studio (2 Jan 2027): queued cap_jobs → dispatch cap.yml (whisper + libass + rembg). Checked every minute.
let capChk = 0;
async function capKick() {
  const tk = process.env.GH_TOKEN, repo = process.env.GITHUB_REPOSITORY; if (!tk || !repo) return;
  if (Date.now() - capChk < 50e3) return; capChk = Date.now();
  const H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
  try {
    const p = await sup({ action: 'w_cap_peek' }); if (!p.queued) return;
    const r = await (await fetch(`https://api.github.com/repos/${repo}/actions/workflows/cap.yml/runs?per_page=3`, { headers: H })).json();
    if ((r.workflow_runs || []).some((x) => x.status !== 'completed')) return;
    const d = await fetch(`https://api.github.com/repos/${repo}/actions/workflows/cap.yml/dispatches`, { method: 'POST', headers: H, body: JSON.stringify({ ref: 'main' }) });
    console.log('cap kicked', d.status);
  } catch (e) { console.error('capKick', e); }
}
(async () => {
  // stay on duty (GitHub cron is slow): pick up new jobs within ~1 min for up to STAY minutes
  const t0 = Date.now(), STAY = Number(process.env.STAY_MIN || 0) * 60e3; let n = 0;
  for (;;) {
    if (!process.env.KIND) await capKick();   // fast lane: captions shouldn't wait behind long renders
    if (await one()) { n++; continue; }
    if (!process.env.KIND) { await newsKick(); await mktKick(); await factKick(); await amzKick(); await capKick(); }
    if (Date.now() - t0 > STAY) break;
    await new Promise(r => setTimeout(r, 60e3));
  }
  console.log('jobs done:', n);
})().catch(e => { console.error(e); process.exit(1); });
