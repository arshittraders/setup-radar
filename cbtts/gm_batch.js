// Fewer Gemini TTS requests (Tier 1 limit: 10/min, 100/day for gemini-2.5-flash TTS — 9 Dec 2026 we hit 150/day).
// All lines of the SAME voice go in ONE request (max 10 lines), the take is split at the longest silences (toon/split.js),
// and each part is checked against its text length. Anything that fails stays null → caller falls back to 1 request per line.
// usage: const pre = await batchTts(items, call)   items [{text, voice, style}], call(text, voice, style) → {pcm, mime}
//        pre[i] = {pcm (base64 s16le 24 kHz mono), mime} or null
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const { splitTake } = require('./split');
const clean = (s) => String(s || '').replace(/\s*Say exactly:?\s*$/i, '').trim();
let lastCall = 0;
async function pace() { const w = lastCall + 7000 - Date.now(); if (w > 0) await new Promise((r) => setTimeout(r, w)); lastCall = Date.now(); }   // ≤ ~8 requests/min per process
async function batchTts(items, call, log = console.log) {
  const res = items.map(() => null);
  if (process.env.GM_BATCH === '0') return res;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'gmb-'));
  const groups = {}; items.forEach((it, i) => { if (it && it.text) (groups[it.voice] = groups[it.voice] || []).push(i); });
  for (const [voice, all] of Object.entries(groups)) for (let c = 0; c < all.length; c += 10) {
    const ix = all.slice(c, c + 10); if (ix.length < 2) continue;   // single line: normal request is the same cost
    const styles = ix.map((i) => clean(items[i].style)), same = styles.every((s) => s === styles[0]);
    const prompt = (same && styles[0] ? styles[0] + '\n\n' : '') +
      `Read these ${ix.length} separate lines out loud, in order, in the same voice. After every line take a clear full one-second pause. Do not read the dots, the numbers or these instructions.` +
      (same ? '' : '\nHow to say each line, in order (direction only — never read it aloud):\n' + styles.map((s, n) => `${n + 1}) ${s || 'natural'}`).join('\n')) + '\nLines:';
    const text = ix.map((i) => String(items[i].text).replace(/\*/g, '').trim()).join('\n\n... ...\n\n');
    for (let a = 1; a <= 3; a++) {
      try {
        await pace();
        const j = await call(text, voice, prompt); if (!j || !j.pcm) throw new Error('no audio ' + JSON.stringify(j || {}).slice(0, 120));
        const rate = (/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1], raw = path.join(dir, `t${c}.pcm`), wav = path.join(dir, `t${c}.wav`);
        fs.writeFileSync(raw, Buffer.from(j.pcm, 'base64'));
        execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String(rate), '-ac', '1', '-i', raw, wav]);
        const outs = ix.map((i) => path.join(dir, `p${i}.wav`)), cuts = splitTake(wav, ix.length, outs);
        // sanity: every part's length must roughly match its share of the text (a wrong split would shift all lines)
        const chars = ix.map((i) => String(items[i].text).length), tc = chars.reduce((x, y) => x + y, 0), td = cuts[cuts.length - 1];
        ix.forEach((_, n) => { const r = (cuts[n + 1] - cuts[n]) / (td * chars[n] / tc); if (r < 0.3 || r > 3.2) throw new Error(`split check: line ${n + 1} ratio ${r.toFixed(2)}`); });
        ix.forEach((i, n) => {
          const pcm = path.join(dir, `p${i}.pcm`);
          execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', outs[n], '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.12', '-f', 's16le', '-ar', '24000', '-ac', '1', pcm]);
          res[i] = { pcm: fs.readFileSync(pcm).toString('base64'), mime: 'audio/L16;rate=24000', batch: true };
        });
        log('gm batch ok', voice, ix.length, 'lines in 1 request'); break;
      } catch (e) {
        const m = String(e.message || e); log('gm batch retry', voice, a, m.slice(0, 160));
        if (/\b402\b|prepayment|credits are depleted/i.test(m)) return res;   // Gemini credits out → caller's fallback (edge-tts)
        if (/split/.test(m) && a >= 2) break;   // keeps mis-splitting → per-line fallback
        await new Promise((r) => setTimeout(r, (/429/.test(m) ? 25000 : 8000) * a));
      }
    }
  }
  return res;
}
module.exports = { batchTts, pace };
