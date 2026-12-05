// Build one short end-to-end: fetch script + voice from /api/shorts, then render.
// usage: OIDC=<token> node shorts/make.js <lesson|candle|news> <day> <outdir>
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const API = process.env.SHORTS_API || 'https://setup-radar.vercel.app/api/shorts';
const [kind, dayArg, outArg] = process.argv.slice(2);
const day = Number(dayArg) || 1;
const out = path.resolve(outArg || 'job');
fs.mkdirSync(out, { recursive: true });

let COST = { usd: 0, steps: {} };
async function call(body, tries = 3) {
  for (let i = 1; ; i++) {
    if (process.env.ACTIONS_ID_TOKEN_REQUEST_URL) try {   // fresh OIDC every call (long clone runs outlive the first token)
      const t = await (await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=setup-radar-shorts', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } })).json(); if (t.value) process.env.OIDC = t.value;
    } catch (_) { }
    const r = await fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + process.env.OIDC }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({ ok: false, error: 'bad json ' + r.status }));
    if (j.cost && j.cost.usd) { COST.usd += j.cost.usd; COST.steps[body.action] = (COST.steps[body.action] || 0) + j.cost.usd; }
    if (j.ok) return j;
    if (i >= tries) throw new Error(JSON.stringify(j).slice(0, 400));
    await new Promise(r => setTimeout(r, 4000 * i));
  }
}

(async () => {
  let S, sources;
  if (kind === 'news') { const j = await call({ action: 'news' }); S = j.script; sources = j.sources; }
  else if (kind === 'setup') {
    execFileSync('node', [path.join(__dirname, 'backtest.js'), String(day), path.join(out, 'bt.json')], { stdio: 'inherit' });
    S = require('./setupscript').build(JSON.parse(fs.readFileSync(path.join(out, 'bt.json'), 'utf8')), day);
  }
  else {
    const fixed = path.join(__dirname, 'scripts', `${kind}-${String(day).padStart(2, '0')}.json`);
    if (fs.existsSync(fixed)) {
      const CUR = require('./curriculum.json'), c = (kind === 'candle' ? CUR.candles : CUR.lessons)[day - 1];
      S = { kind, day, topic: c.t, bias: c.bias, shape: c.shape, badge: (kind === 'candle' ? 'CANDLE ' : 'LESSON ') + String(day).padStart(2, '0') + ' / 90', ...JSON.parse(fs.readFileSync(fixed, 'utf8')) };
    } else S = (await call({ action: 'script', kind, day })).script;
  }
  if (!Array.isArray(S.scenes) || S.scenes.length < 3) throw new Error('bad script');
  S.scenes = S.scenes.slice(0, 7);

  const nx = day + 1;
  const fixedOutro = S.outroSay;
  if (kind === 'lesson') { S.next = day < 90 ? `Kal: Lesson ${nx}/90 🔥` : '90 din poore! 🎉'; S.outroSay = day < 90 ? `रोज़ एक नया lesson। Follow करो और Setup Radar app free में download करो, link bio में है। कल मिलते हैं Lesson ${nx} में!` : `बधाई हो, आपने 90 दिन पूरे किए! Setup Radar app पर practice जारी रखो, link bio में है।`; }
  else if (kind === 'candle') { S.next = day < 90 ? `Kal: Candle ${nx}/90 🕯️` : '90 candles poori! 🎉'; S.outroSay = day < 90 ? `ऐसे ही रोज़ एक नई candle सीखो। Follow करो, और Setup Radar app free में, link bio में। कल मिलते हैं Candle ${nx} में!` : `90 candles पूरी! Setup Radar app पर chart practice जारी रखो, link bio में है।`; }
  else if (kind === 'setup') { S.next = 'Kal 12 baje: naya setup 📊'; S.outroSay = `ऐसे ही रोज़ दोपहर 12 बजे एक नए setup का सच, असली data के साथ। Follow करो, और Setup Radar app free में, link bio में है।`; }
  else { S.next = 'Roz subah 8:30 baje 📰'; S.outroSay = `ऐसी ही रोज़ की market news के लिए follow करो। F&O सीखना है तो Setup Radar app free में, link bio में है।`; }

  if (fixedOutro) S.outroSay = fixedOutro;
  const V = { voice: process.env.VOICE || undefined, style: process.env.STYLE || undefined };
  const CLONE = process.env.CLONE_REF && fs.existsSync(process.env.CLONE_REF);
  const lines = S.scenes.map((x) => x.say).concat(S.outroSay), dsts = S.scenes.map((_, i) => path.join(out, `a${i}.mp3`)).concat(path.join(out, 'outro.mp3'));
  let pairs = [];
  if (CLONE && process.env.GM_SRC === '1') {   // 5 Dec (owner: "emotions nahi, fake lagti hai") → emotional Gemini source + Chatterbox VC into his voice, 1.12x
    const GV = process.env.GM_VOICE || 'Charon';
    const STY = 'You are an energetic, confident Indian trading mentor talking to your followers in a YouTube Short. Speak natural Hinglish exactly as written, fast-paced and lively, with real emotion — excitement on the key point, a serious warning tone when talking about risk or losses, a friendly smile in the outro. Like a real person talking, not a news reader, not robotic. Say exactly:';
    fs.writeFileSync(path.join(out, 'lines.json'), JSON.stringify(lines));
    try { execFileSync('node', [path.join(__dirname, '..', 'cbtts', 'gm_src.js'), path.join(out, 'lines.json'), GV, STY], { stdio: 'inherit', cwd: out }); } catch (e) { console.error('gemini src failed', e.message); }
    pairs = lines.map((_, i) => [path.join(out, 'src', `${GV}-${i}.wav`), dsts[i]]).filter(([a]) => fs.existsSync(a));
  }
  for (let i = 0; i < lines.length; i++) {   // fallback / default voice for any line without an emotional source
    if (pairs.some(([, d]) => d === dsts[i])) continue;
    const j = await call({ action: 'tts', text: lines[i], ...V, ...(CLONE && !process.env.STYLE ? { style: 'mentor' } : {}) });
    fs.writeFileSync(dsts[i], Buffer.from(j.mp3, 'base64'));
    if (CLONE) { fs.renameSync(dsts[i], dsts[i] + '.src.mp3'); pairs.push([dsts[i] + '.src.mp3', dsts[i]]); }
  }
  if (CLONE && pairs.length) execFileSync('python3', [path.join(__dirname, 'vc_files.py'), process.env.CLONE_REF, process.env.VC_TEMPO || '1.12', ...pairs.map((p) => p.join(':'))], { stdio: 'inherit' });
  fs.writeFileSync(path.join(out, 'script.json'), JSON.stringify(S, null, 1));
  if (sources) fs.writeFileSync(path.join(out, 'sources.json'), JSON.stringify(sources, null, 1));
  const cf = path.join(out, 'cost-align.txt'); try { fs.unlinkSync(cf); } catch (_) { }
  execFileSync('node', [path.join(__dirname, 'render.js'), out], { stdio: 'inherit', env: { ...process.env, COST_FILE: cf } });
  try { const a = fs.readFileSync(cf, 'utf8').split('\n').filter(Boolean).reduce((x, y) => x + Number(y), 0); COST.usd += a; COST.steps.align = (COST.steps.align || 0) + a; } catch (_) { }
  // caption file for posting
  const seo = require('./seo').build(S);
  fs.writeFileSync(path.join(out, 'meta.json'), JSON.stringify({ kind, day: S.day, ...(kind === 'setup' ? { setup_id: S.setup_id } : {}), ...seo, cost: COST }, null, 1));
  console.log('TITLE:', S.title);
})().catch(e => { console.error(e); process.exit(1); });
