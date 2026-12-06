// Tingu Ki Pathshala — signature tune (original, code-made, no samples → copyright-safe).
// Bansuri-like lead + dholak (kaharwa) + bass, G major, 140 bpm. Same tune in EVERY Tingu video = channel identity.
// const TH = require('./theme.js'); TH.play(Float32Array, SR, t0, { bars:[0,1,2,3], lead:1, drum:1, gain:1 }) → returns end time
const BPM = 140, E8 = 60 / BPM / 2, BAR = E8 * 8;
// melody per bar: [midi or 0=rest, length in 8ths]
const MEL = [
  [[74, 1], [71, 1], [74, 1], [71, 1], [76, 2], [74, 2]],          // Tin-gu Tin-gu, ho-o
  [[72, 1], [71, 1], [69, 1], [67, 1], [69, 3], [0, 1]],
  [[74, 1], [71, 1], [74, 1], [71, 1], [79, 2], [78, 1], [76, 1]],
  [[74, 1], [76, 1], [74, 1], [71, 1], [67, 2], [0, 2]],           // cadence on G
];
const CH = [[43, 55, 59, 62], [38, 54, 57, 60], [40, 55, 59, 64], [38, 43, 55, 59]];   // G, D7, Em, D→G (bass first)
const hz = m => 440 * Math.pow(2, (m - 69) / 12);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647 * 2 - 1;

function flute(A, SR, t0, f, d, g) {   // bansuri-ish: breathy additive tone with delayed vibrato
  const o = Math.floor(t0 * SR), N = Math.floor((d + 0.12) * SR);
  for (let i = 0; i < N && o + i < A.length; i++) {
    const t = i / SR, vib = 1 + 0.006 * Math.sin(2 * Math.PI * 5.5 * t) * Math.min(1, Math.max(0, (t - 0.12) / 0.15));
    const env = Math.min(1, t / 0.025) * (t < d ? 1 : Math.exp(-(t - d) * 30)) * (0.85 + 0.15 * Math.exp(-t * 6));
    const ph = 2 * Math.PI * f * vib * t;
    A[o + i] += g * env * (Math.sin(ph) + 0.35 * Math.sin(2 * ph) + 0.12 * Math.sin(3 * ph) + 0.05 * rnd());
  }
}
function pluck(A, SR, t0, f, d, g) {
  const o = Math.floor(t0 * SR);
  for (let i = 0; i < d * SR && o + i < A.length; i++) { const t = i / SR; A[o + i] += g * Math.exp(-t * 5) * (Math.sin(2 * Math.PI * f * t) + 0.3 * Math.sin(4 * Math.PI * f * t)); }
}
function drum(A, SR, t0, kind, g) {   // dholak: 'dha' (bass+slap), 'ge' (bass), 'na' (high slap)
  const o = Math.floor(t0 * SR);
  for (let i = 0; i < 0.35 * SR && o + i < A.length; i++) {
    const t = i / SR; let v = 0;
    if (kind !== 'na') v += Math.sin(2 * Math.PI * (75 + 70 * Math.exp(-t * 25)) * t) * Math.exp(-t * 11) * 0.7;
    if (kind !== 'ge') v += (Math.sin(2 * Math.PI * 520 * t) * 0.5 + rnd() * 0.5) * Math.exp(-t * 38) * 0.7;
    A[o + i] += v * g;
  }
}
const KAH = [['dha', 0], ['na', 2], ['ge', 3], ['na', 4], ['dha', 6], ['na', 7]];

function play(A, SR, t0, o = {}) {
  const bars = o.bars || [0, 1, 2, 3], g = o.gain ?? 1, lead = o.lead ?? 1, dr = o.drum ?? 1;
  bars.forEach((b, k) => {
    const tb = t0 + k * BAR; let t = tb;
    for (const [m, l] of MEL[b]) { if (m) flute(A, SR, t, hz(m), l * E8 * 0.92, 0.22 * g * lead); t += l * E8; }
    const c = CH[b]; pluck(A, SR, tb, hz(c[0]), BAR * 0.5, 0.22 * g); pluck(A, SR, tb + BAR / 2, hz(c[0] + (b === 3 ? 5 : 7)), BAR * 0.5, 0.18 * g);
    for (let e = 0; e < 8; e += 2) for (const m of c.slice(1)) pluck(A, SR, tb + (e + 1) * E8, hz(m), E8 * 1.5, 0.035 * g);
    for (const [kd, p] of KAH) drum(A, SR, tb + p * E8, kd, 0.3 * g * dr);
  });
  if (o.final) { drum(A, SR, t0 + bars.length * BAR, 'dha', 0.45 * g); flute(A, SR, t0 + bars.length * BAR, hz(79), E8 * 3, 0.14 * g); pluck(A, SR, t0 + bars.length * BAR, hz(43), 1.2, 0.3 * g); }
  return t0 + bars.length * BAR + (o.final ? E8 * 3 : 0);
}
module.exports = { play, BAR, E8, NAME: 'Tingu Ki Pathshala Theme' };
