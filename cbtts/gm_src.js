// Emotional source lines from Gemini TTS (worker OIDC) → src/<voice>-<i>.wav. usage: node cbtts/gm_src.js lines.json "Voice1,Voice2" "style"
const fs = require('fs'), { execFileSync } = require('child_process');
const [LJ, VOICES, STYLE] = process.argv.slice(2), lines = JSON.parse(fs.readFileSync(LJ, 'utf8'));
const FN = 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
const tok = async () => (await (await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } })).json()).value;
(async () => {
  fs.mkdirSync('src', { recursive: true });
  for (const v of VOICES.split(',')) for (let i = 0; i < lines.length; i++) {
    for (let a = 1; a <= 3; a++) {
      const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await tok() }, body: JSON.stringify({ action: 'w_tts', text: lines[i], voice: v, style: STYLE }) });
      const j = await r.json().catch(() => ({}));
      if (j.pcm) { fs.writeFileSync('t.pcm', Buffer.from(j.pcm, 'base64')); const rate = (/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1];
        execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String(rate), '-ac', '1', '-i', 't.pcm', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', `src/${v}-${i}.wav`]); console.log(v, i, 'ok'); break; }
      console.log(v, i, 'retry', JSON.stringify(j).slice(0, 120)); await new Promise((s) => setTimeout(s, 8000 * a));
    }
  }
})().catch((e) => { console.error(e); process.exit(1); });
