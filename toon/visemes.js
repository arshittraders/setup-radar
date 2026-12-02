// Hindi (Devanagari) text + audio loudness envelope → per-frame mouth shapes (visemes).
// No ASR needed: syllables (aksharas) are read from the script text and spread over the voiced parts of the line.
// Output per frame: [open 0..1, wide 0.5..1.4, round 0..1, lipsClosed 0..1 (M/B/P), teethOnLip 0..1 (F/V)]
const CONS = /[क-हक़-य़]/, MATRA = /[ा-ौॢॣ]/, VOW = /[अ-औॠॡ]/;
const HAL = '्', NUK = '़';
const LAB = new Set(['प', 'फ', 'ब', 'भ', 'म']), FV = new Set(['व']);
const VCLS = { 'ा': 'A', 'आ': 'A', 'अ': 'a', 'ि': 'I', 'इ': 'I', 'ी': 'I', 'ई': 'I', 'ु': 'U', 'उ': 'U', 'ू': 'U', 'ऊ': 'U', 'ृ': 'I', 'ऋ': 'I',
  'े': 'E', 'ए': 'E', 'ै': 'E', 'ऐ': 'E', 'ो': 'O', 'ओ': 'O', 'ौ': 'O', 'औ': 'O', 'ॉ': 'O', 'ऑ': 'O', 'ॅ': 'E' };
//            open  wide  round
const SHAPE = { rest: [0, 0.95, 0], M: [0, 1.0, 0], F: [0.12, 1.05, 0], C: [0.28, 1.0, 0.1], A: [1.0, 1.08, 0.08], a: [0.68, 1.0, 0.1],
  E: [0.55, 1.32, 0], I: [0.4, 1.36, 0], O: [0.78, 0.72, 0.85], U: [0.34, 0.6, 1.0] };

function syllables(text) {   // → [{c:'M'|'F'|'C'|'', v:'A'|...}]
  const ch = [...text.normalize('NFC')], out = [];
  for (let i = 0; i < ch.length; i++) {
    const c = ch[i];
    if (VOW.test(c)) { out.push({ c: '', v: VCLS[c] || 'a' }); continue; }
    if (!CONS.test(c)) continue;
    let onset = 'C';                       // cluster: consonant (+nukta) (+halant consonant)* + matra?
    const take = (x, nx) => { if (LAB.has(x)) onset = (x === 'फ' && nx === NUK) ? 'F' : 'M'; else if (FV.has(x)) onset = 'F'; };
    take(c, ch[i + 1]);
    let j = i + 1; if (ch[j] === NUK) j++;
    while (ch[j] === HAL && CONS.test(ch[j + 1] || '')) { take(ch[j + 1], ch[j + 2]); j += 2; if (ch[j] === NUK) j++; }
    let v;
    if (MATRA.test(ch[j] || '')) { v = VCLS[ch[j]] || 'a'; j++; }
    else if (ch[j] === HAL) { v = ''; j++; }
    else { const nx = ch[j] || ' '; v = (/[\s,.!?।…]/.test(nx) || nx === undefined) ? '' : 'a'; }   // word-final schwa is silent
    out.push({ c: onset, v });
    i = j - 1;
  }
  return out.length ? out : [{ c: 'C', v: 'a' }];
}

function track(text, env) {   // env: per-frame loudness 0..1 (already normalised)
  const N = env.length, syl = syllables(text), on = env.map((e) => e > 0.12);
  // voiced runs (close tiny gaps)
  for (let i = 1; i < N - 1; i++) if (!on[i] && on[i - 1] && on[i + 1]) on[i] = true;
  const runs = []; let s = -1;
  for (let i = 0; i <= N; i++) { if (i < N && on[i]) { if (s < 0) s = i; } else if (s >= 0) { runs.push([s, i]); s = -1; } }
  const tgt = Array.from({ length: N }, () => ({ k: 'rest', a: 0 }));
  const voiced = runs.reduce((a, r) => a + r[1] - r[0], 0) || 1;
  let si = 0, acc = 0;
  for (const [a, b] of runs) {   // give each run its share of syllables, in order
    acc += b - a; const upto = Math.min(syl.length, Math.round(syl.length * acc / voiced));
    const n = Math.max(1, upto - si), len = (b - a) / n;
    for (let k = 0; k < n; k++) {
      const sy = syl[Math.min(syl.length - 1, si + k)], f0 = a + k * len, f1 = a + (k + 1) * len;
      for (let f = Math.floor(f0); f < Math.ceil(f1) && f < b; f++) {
        const p = (f - f0) / Math.max(1, len);
        const key = (p < 0.34 && sy.c && sy.c !== 'C') ? sy.c : (p < 0.2 && sy.c === 'C') ? 'C' : (sy.v || sy.c || 'C');
        tgt[f] = { k: key, a: env[f] };
      }
    }
    si = Math.min(syl.length, si + n);
  }
  // smooth: fast attack for closures, softer elsewhere; mouth always shuts in pauses
  const out = []; let cur = [0, 0.95, 0, 0, 0];
  for (let f = 0; f < N; f++) {
    const { k, a } = tgt[f], S = SHAPE[k] || SHAPE.C;
    const amp = k === 'rest' ? 0 : Math.min(1, 0.45 + 0.75 * a);
    const want = [S[0] * amp, S[1], S[2], k === 'M' ? 1 : 0, k === 'F' ? 1 : 0];
    const al = k === 'M' || k === 'rest' ? 0.75 : 0.55;
    cur = cur.map((c, i) => c + (want[i] - c) * al);
    out.push(cur.map((x) => +x.toFixed(2)));
  }
  if (out.length) out[out.length - 1] = [0, 0.95, 0, 0, 0];
  return out;
}
module.exports = { syllables, track };
