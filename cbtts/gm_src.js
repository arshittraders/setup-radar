// Emotional source lines from Gemini TTS (worker OIDC) → src/<voice>-<i>.wav. usage: node cbtts/gm_src.js lines.json "Voice1,Voice2" "style"
const fs = require('fs'), { execFileSync } = require('child_process');
const [LJ, VOICES, STYLE] = process.argv.slice(2), lines = JSON.parse(fs.readFileSync(LJ, 'utf8'));
// per-line emotion: a line may be {"text": "...", "emo": "laugh"} — the emotion is acted by Gemini, then Chatterbox VC keeps it in the owner's voice
const EMO = {
  laugh: 'Say it while genuinely laughing — giggles breaking into the words, a real belly laugh at the end:',
  giggle: 'Say it with a soft amused giggle, smiling through the words:',
  whisper: 'Whisper it very softly and secretively, breathy, close to the microphone:',
  excited: 'Say it with big excitement and energy, voice rising, almost shouting with joy:',
  sad: 'Say it sadly and slowly, voice heavy and close to crying:',
  cry: 'Say it while crying — voice breaking, sniffling between words:',
  angry: 'Say it angrily and sharply, frustrated, with force on key words:',
  shout: 'Shout it loudly as if calling someone far away:',
  scared: 'Say it scared and trembling, breath shaky, in a hurried low voice:',
  shock: 'Say it in complete shock and disbelief, gasping first:',
  sarcastic: 'Say it sarcastically, with a mocking smirk in the voice:',
  calm: 'Say it calmly and warmly, slow and reassuring:',
  proud: 'Say it proudly and confidently, chest out, strong voice:',
  romantic: 'Say it softly and lovingly, warm and gentle:',
  tired: 'Say it tired and sleepy, yawning slightly, low energy:',
  sigh: 'Start with a long sigh, then say it in a tired, fed-up voice:',
};
const LINE = (l) => typeof l === 'string' ? { text: l, style: STYLE } : { text: l.text, style: (EMO[l.emo] ? 'Speak natural Hindi. ' + EMO[l.emo] : STYLE) };
const { batchTts, pace } = require('./gm_batch');
const FN = 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
const tok = async () => (await (await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } })).json()).value;
(async () => {
  fs.mkdirSync('src', { recursive: true });
  const W = async (text, voice, style) => { await pace(); const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await tok() }, body: JSON.stringify({ action: 'w_tts', text, voice, style }) }); return r.json().catch(() => ({})); };
  for (const v of VOICES.split(',')) {
  const pre = await batchTts(lines.map((l, i) => fs.existsSync(`src/${v}-${i}.wav`) ? null : { text: LINE(l).text, voice: v, style: LINE(l).style }), W);   // 1 request per 10 lines
  for (let i = 0; i < lines.length; i++) {
    if (fs.existsSync(`src/${v}-${i}.wav`)) { console.log(v, i, 'keep existing'); continue; }
    for (let a = 1; a <= 7; a++) {   // 429 (shared Gemini quota): retry longer
      const j = (a === 1 && pre[i]) || await W(LINE(lines[i]).text, v, LINE(lines[i]).style);
      if (j.pcm) { fs.writeFileSync('t.pcm', Buffer.from(j.pcm, 'base64')); const rate = (/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1];
        execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String(rate), '-ac', '1', '-i', 't.pcm', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse', `src/${v}-${i}.wav`]); console.log(v, i, 'ok'); break; }
      console.log(v, i, 'retry', JSON.stringify(j).slice(0, 120)); await new Promise((s) => setTimeout(s, 12000 * a));
    }
  }
  }
})().catch((e) => { console.error(e); process.exit(1); });
