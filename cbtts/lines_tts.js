// Character dialogue, free: each line {text, voice (Gemini voice), emo, who} → tn-l<N>.mp3 (Gemini TTS via Studio w_tts, OIDC).
// usage: node cbtts/lines_tts.js lines.json outdir
const fs = require('fs'), { execFileSync } = require('child_process');
const [LJ, OUT] = process.argv.slice(2), L = JSON.parse(fs.readFileSync(LJ, 'utf8'));
const { batchTts, pace } = require('./gm_batch');
const FN = 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
const EMO = {   // 15 core: laugh whisper excited sad cry angry shout scared shock sarcastic calm proud sheepish suspicious tired (+ giggle, sigh)
  laugh: 'genuinely laughing — giggles breaking into the words, laughing out loud at the end', giggle: 'with a soft amused giggle',
  whisper: 'whispering softly and secretively', excited: 'very excited and energetic', sad: 'sad, slow, close to tears', cry: 'crying, voice breaking',
  angry: 'angry and sharp, scolding loudly', shout: 'shouting loudly', scared: 'scared and trembling', shock: 'shocked, gasping first',
  sarcastic: 'sarcastic, mocking', calm: 'calm and warm', proud: 'proud and show-off, smug', sheepish: 'sheepish and embarrassed, nervous little laugh',
  suspicious: 'suspicious, slowly, narrowing eyes', tired: 'tired and lazy, yawning', sigh: 'starting with a long sigh, fed up',
};
const tok = async () => (await (await fetch(process.env.ACTIONS_ID_TOKEN_REQUEST_URL + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN } })).json()).value;
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const ONLY = (process.env.ONLY || '').split(',').filter(Boolean).map(Number);   // regenerate just these lines (voice check)
  const STY = (l) => l.style || `You are ${l.who_desc || 'an Indian character'}. Speak natural, colloquial Hindi (Indian accent, not news-reader Hindi), ${EMO[l.emo] || 'natural and expressive'}. Act it like a cartoon voice actor. Say exactly:`;
  const W = async (text, voice, style) => { await pace(); const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await tok() }, body: JSON.stringify({ action: 'w_tts', text, voice, style }) }); return r.json().catch(() => ({})); };
  const need = (i) => !(ONLY.length && !ONLY.includes(i)) && !(process.env.KEEP && fs.existsSync(`${OUT}/tn-l${i + 1}.mp3`));
  const pre = await batchTts(L.map((l, i) => need(i) ? { text: l.text, voice: l.voice, style: STY(l) } : null), W);   // 1 request per voice instead of per line
  for (let i = 0; i < L.length; i++) {
    if (ONLY.length && !ONLY.includes(i)) continue;
    if (process.env.KEEP && fs.existsSync(`${OUT}/tn-l${i + 1}.mp3`)) { console.log(i, 'keep existing'); continue; }   // re-run after 429: only missing lines
    const l = L[i], style = STY(l);
    for (let a = 1; a <= 6; a++) {
      const j = (a === 1 && pre[i]) || await W(l.text, l.voice, style);
      if (j.pcm) { fs.writeFileSync('t.pcm', Buffer.from(j.pcm, 'base64')); const rate = (/rate=(\d+)/.exec(j.mime || '') || [0, 24000])[1];
        execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', String(rate), '-ac', '1', '-i', 't.pcm', '-af', 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-16', '-b:a', '160k', `${OUT}/tn-l${i + 1}.mp3`]); console.log(i, l.voice, l.emo, 'ok'); break; }
      console.log(i, 'retry', JSON.stringify(j).slice(0, 100)); await new Promise((s) => setTimeout(s, 10000 * a));
    }
  }
})().catch((e) => { console.error(e); process.exit(1); });
