// xr/build.mjs — Kiwtech Studio "Explainer Reels" engine (HyperFrames: HTML + GSAP → video).
// node build.mjs <script.json> <segs.json> <words.json|-> <amp.json> <outDir> [seed]
// Look: light/violet-ray/dark scenes, top handle + live meter, bold title with an italic serif accent word,
// one animated white UI widget per line (counter, compare, checklist, chat, ring, donut, bars, timeline, fact, cards),
// word-by-word captions (spoken word in a white box). Every video differs: seed picks palette, scene order, widget motion.
import fs from 'fs';
import path from 'path';

const [, , SCRIPT, SEGS, WORDS, AMP, OUT, SEEDA] = process.argv;
const S = JSON.parse(fs.readFileSync(SCRIPT, 'utf8'));
const segs = JSON.parse(fs.readFileSync(SEGS, 'utf8'));
let W = [];
try { if (WORDS && WORDS !== '-') { const j = JSON.parse(fs.readFileSync(WORDS, 'utf8')); W = (Array.isArray(j) ? j : j.words || []).map((w) => ({ start: w.start ?? w.s, end: w.end ?? w.e, word: w.word ?? w.w })).filter((w) => w.start != null); } } catch (e) { W = []; }

const SEEDN = Number.isFinite(+SEEDA) && SEEDA !== '' ? +SEEDA : (SEEDA ? [...String(SEEDA)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 100000, 7) : (S.seed || 7));   // non-numeric seed (e.g. 'pib1') used to give NaN → every scene fell back to dark
let seed = (SEEDN * 48271 + 12345) % 2147483647;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const pick = (a) => a[Math.floor(rnd() * a.length)];

const LEAD = 0.25, TAIL = 1.3, WD = 1080, HT = 1920, FPS = 30;
const PALS = [
  { acc: '#6D4AFF', ray: '#5B3DF5', ray2: '#4527D9', soft: '#EDE7FF', hi: '#FFD34D' },
  { acc: '#0FA968', ray: '#0E9F6E', ray2: '#087A54', soft: '#E3F8EE', hi: '#FFE066' },
  { acc: '#F0532B', ray: '#EE5A24', ray2: '#C8410F', soft: '#FFEDE5', hi: '#FFF06A' },
  { acc: '#1F7AEC', ray: '#2563EB', ray2: '#1747B8', soft: '#E4EEFF', hi: '#FFD34D' },
  { acc: '#D6336C', ray: '#C2255C', ray2: '#9C1B47', soft: '#FFE3EE', hi: '#FFE066' },
];
const P0 = S.palette != null ? PALS[S.palette % PALS.length] : pick(PALS);
const P = S.pal ? { ...P0, ...S.pal } : P0;   // per-channel brand colours (e.g. client orange theme)
const HANDLE = S.handle || '@kiwtech.studio', METER = S.meter || 'CLARITY', WM = S.watermark ?? '© Studio Kiwtech';
const vdur = segs[segs.length - 1][1];
const D = +(vdur + LEAD + TAIL).toFixed(2);
const r2 = (x) => Math.round(x * 100) / 100;
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const norm = (s) => String(s).toLowerCase().replace(/[^a-z0-9%₹]/g, '');
const ttl = (s) => esc(s).replace(/\*([^*]+)\*/g, '<em>$1</em>');

// scene themes: start light or dark, then cycle so neighbours differ
const LT = (th) => th === 'light' || (th === 'ray' && S.rayInk === 'dark');   // yellow ray scenes use dark ink
const TH = Array.isArray(S.themes) && S.themes.length ? S.themes : ['light', 'ray', 'dark'];   // S.themes e.g. ['light','ray'] = no dark scenes
let tk = Math.floor(rnd() * 3);
const L = S.lines.map((l, i) => {
  const th = l.theme || TH[(tk + i) % TH.length];
  return { ...l, i, th, s: segs[i][0] + LEAD, e: segs[i][1] + LEAD };
});

// word timings: whisper onsets inside the line window mapped by position, else letter-weighted spread
for (const l of L) {
  const toks = l.text.split(/\s+/).filter((t) => t && !/^[—–\-…]+$/.test(t));
  const keys = new Set((l.key || []).map(norm));
  const ww = W.filter((w) => w.start + LEAD >= l.s - 0.15 && w.start + LEAD < l.e + 0.1);
  const len = toks.map((t) => Math.max(2, norm(t).length)), tot = len.reduce((a, b) => a + b, 0);
  let acc = 0;
  l.words = toks.map((t, k) => {
    let st;
    if (ww.length >= Math.max(2, toks.length * 0.5)) st = ww[Math.min(ww.length - 1, Math.floor((k * ww.length) / toks.length))].start + LEAD;
    else st = l.s + ((l.e - l.s) * acc) / tot;
    acc += len[k];
    return { t, st: r2(st), key: keys.has(norm(t)) };
  });
  for (let k = 1; k < l.words.length; k++) if (l.words[k].st < l.words[k - 1].st) l.words[k].st = l.words[k - 1].st;
}

const BASE = `*{box-sizing:border-box;margin:0;padding:0}`;
const bgCSS = (id, th) => th === 'light'
  ? `#${id} .bg{position:absolute;inset:0;background:${S.lightBg || 'linear-gradient(165deg,#FBF8FF 0%,#FFF6EC 55%,#EEF5FF 100%)'}}
     #${id} .blob{position:absolute;border-radius:50%;filter:blur(60px);opacity:.55}`
  : th === 'ray'
  ? `#${id} .bg{position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,${P.ray} 0%,${P.ray2} 75%)}
     #${id} .rays{position:absolute;left:50%;top:42%;width:3400px;height:3400px;margin:-1700px 0 0 -1700px;background:repeating-conic-gradient(rgba(255,255,255,.07) 0deg 6deg,transparent 6deg 15deg);border-radius:50%}
     #${id} .vig{position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,transparent 40%,rgba(0,0,0,.28) 100%)}`
  : `#${id} .bg{position:absolute;inset:0;background:radial-gradient(1100px 900px at 50% 40%,#1D1640 0%,#0E0B1C 60%,#07060E 100%)}
     #${id} .blob{position:absolute;border-radius:50%;filter:blur(70px);opacity:.5}`;
const bgHTML = (id, th) => th === 'light'
  ? `<div class="bg"></div><div class="blob" id="${id}-b1" style="width:620px;height:620px;left:-160px;top:1150px;background:${P.soft}"></div><div class="blob" id="${id}-b2" style="width:520px;height:520px;left:700px;top:120px;background:#FFE1C7"></div>`
  : th === 'ray'
  ? `<div class="bg"></div><div class="rays" id="${id}-rays"></div><div class="vig"></div>`
  : `<div class="bg"></div><div class="blob" id="${id}-b1" style="width:700px;height:700px;left:-200px;top:300px;background:${P.acc}55"></div><div class="blob" id="${id}-b2" style="width:600px;height:600px;left:600px;top:1200px;background:#3B82F655"></div>`;
const bgJS = (id, th, dur) => th === 'ray'
  ? `tl.fromTo('#${id}-rays',{rotation:0},{rotation:${pick([12, -12, 16, -16])},duration:${r2(dur)},ease:'none'},0);`
  : `tl.fromTo('#${id}-b1',{x:0,y:0},{x:${pick([80, -80, 120])},y:${pick([-90, -140, 60])},duration:${r2(dur)},ease:'sine.inOut'},0);tl.fromTo('#${id}-b2',{x:0,y:0},{x:${pick([-100, 90])},y:${pick([80, 120, -60])},duration:${r2(dur)},ease:'sine.inOut'},0);`;

// ---------- widgets (all on white cards, dark text) ----------
const CARD = `background:#fff;border-radius:34px;box-shadow:0 30px 70px rgba(20,10,60,.22),0 2px 0 rgba(255,255,255,.6) inset;color:#16122B`;
const SFX = [];
// 23 Dec: picture scene — big illustrated card (Ken Burns + tilt-in + flash), headline sticker, emoji sticker, key-word punch
function photo(id, l, dur, start, w) {
  const head = String(w.head || (w.items && w.items[0] && (Array.isArray(w.items[0]) ? w.items[0][1] : w.items[0])) || '').slice(0, 40);
  const emo = w.emoji || pick(['⚡', '🔥', '💡', '🚨', '👀', '😱', '🎯', '🧠']);
  const tilt = pick([-5, 5, -3, 4]), zx = pick([-30, 30, 0]), zy = pick([-24, 0, 20]);
  const css = `#${id} .ph{position:absolute;left:70px;right:70px;top:430px;height:960px;border-radius:44px;overflow:hidden;box-shadow:0 40px 90px rgba(10,6,40,.35);border:12px solid #fff;background:#111}
    #${id} .ph img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform-origin:50% 50%}
    #${id} .ph .gl{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 55%,rgba(0,0,0,.55) 100%)}
    #${id} .ph .fl{position:absolute;inset:0;background:#fff;opacity:0}
    #${id} .ps{position:absolute;left:110px;right:110px;top:1270px;text-align:center}
    #${id} .ps span{display:inline-block;padding:16px 34px;border-radius:22px;background:${P.acc};color:#fff;font:900 46px/1.15 Montserrat;box-shadow:0 14px 34px rgba(0,0,0,.3);transform:rotate(${-tilt / 2}deg)}
    #${id} .pe{position:absolute;right:40px;top:380px;width:170px;height:170px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;font:110px/1 'Noto Color Emoji','Apple Color Emoji',sans-serif;box-shadow:0 18px 40px rgba(0,0,0,.25)}`;
  const html = `<div class="ph" id="${id}-ph"><img id="${id}-im" src="${l.img}"><div class="gl"></div><div class="fl" id="${id}-fl"></div></div>
    ${head ? `<div class="ps" id="${id}-ps"><span>${esc(head)}</span></div>` : ''}<div class="pe" id="${id}-pe">${emo}</div>`;
  const kt = (l.words || []).filter((x) => x.key).map((x) => r2(Math.max(0.3, x.st - start))).slice(0, 3);
  const js = `tl.fromTo('#${id}-ph',{scale:.55,rotation:${tilt * 2},opacity:0,y:120},{scale:1,rotation:${tilt / 3},opacity:1,y:0,duration:.55,ease:'back.out(1.6)'},.05);
    tl.fromTo('#${id}-fl',{opacity:.85},{opacity:0,duration:.35},.12);
    tl.fromTo('#${id}-im',{scale:1.22,x:${zx},y:${zy}},{scale:1.04,x:${-zx / 2},y:${-zy / 2},duration:${r2(Math.max(1, dur))},ease:'none'},0);
    tl.to('#${id}-ph',{rotation:${-tilt / 3},duration:${r2(Math.max(1, dur - 0.6))},ease:'sine.inOut'},.6);
    ${head ? `tl.fromTo('#${id}-ps',{y:80,scale:.4,opacity:0},{y:0,scale:1,opacity:1,duration:.35,ease:'back.out(2.4)'},.45);` : ''}
    tl.fromTo('#${id}-pe',{scale:0,rotation:-90},{scale:1,rotation:0,duration:.4,ease:'back.out(3)'},.6);
    tl.to('#${id}-pe',{y:-18,duration:.6,yoyo:true,repeat:${Math.max(1, Math.floor(dur / 1.2))},ease:'sine.inOut'},1);
    ${kt.map((t) => `tl.fromTo('#${id}-ph',{scale:1.06},{scale:1,duration:.25,ease:'power2.out'},${t});`).join('')}`;
  SFX.push({ t: Math.max(0, start + 0.08), cat: 'pop', g: 0.35 });
  return { css, html, js };
}
function widget(id, l, dur, start) {
  const w = l.w || { type: 'fact', emoji: '✨' };
  if (l.img && w.type !== 'end') return photo(id, l, dur, start, w);
  const T = w.type;
  // reveal times for n items spread through the line (or from word index w.at[k])
  const spread = (n) => Array.from({ length: n }, (_, k) => {
    if (w.at && w.at[k] != null && l.words[w.at[k]]) return r2(Math.max(0.35, l.words[w.at[k]].st - start));
    const a = 0.55, b = Math.max(a + 0.3, dur - 0.9);
    return r2(n === 1 ? a : a + ((b - a) * k) / (n - 1));
  });
  const pop = (sel, t, from = '{y:50,scale:.6,opacity:0}') => `tl.fromTo('${sel}',${from},{y:0,x:0,scale:1,opacity:1,duration:.32,ease:'back.out(2.2)'},${t});`;
  let css = '', html = '', js = '';
  const box = (top, h, extra = '') => `#${id} .wd{position:absolute;left:110px;right:110px;top:${top}px;height:${h}px;${CARD};${extra}}`;
  if (T === 'counter') {
    css = box(560, 560, 'display:flex;flex-direction:column;align-items:center;justify-content:center') + `
      #${id} .cn{white-space:nowrap;font:900 ${Math.min(220, Math.floor(1350 / (String(w.prefix || '').length + String(w.suffix || '').length + String(Math.round(w.to)).length * 1.0 + (w.dec ? 2 : 0) + (w.to >= 1000 ? 1 : 0))))}px/1 Montserrat;color:${P.acc};letter-spacing:-.03em}
      #${id} .cl{font:700 46px Montserrat;color:#4B4566;margin-top:18px}
      #${id} .cs{margin-top:26px;padding:12px 28px;border-radius:40px;background:${P.soft};font:800 34px 'JetBrains Mono',monospace;color:${P.acc}}`;
    html = `<div class="wd" id="${id}-wd"><div class="cn"><span>${esc(w.prefix || '')}</span><span id="${id}-n">${w.from ?? 0}</span><span>${esc(w.suffix || '')}</span></div><div class="cl">${esc(w.label || '')}</div>${w.sub ? `<div class="cs" id="${id}-cs">${esc(w.sub)}</div>` : ''}</div>`;
    const t0 = spread(1)[0];
    js = `{const o={v:${w.from ?? 0}};tl.to(o,{v:${w.to},duration:${r2(Math.min(1.6, dur * 0.45))},ease:'power2.out',onUpdate:()=>{document.getElementById('${id}-n').textContent=o.v.toFixed(${w.dec || 0}).replace(/\\B(?=(\\d{3})+(?!\\d))/g,',')}},${t0});}
      ${w.sub ? pop(`#${id}-cs`, r2(t0 + 1.2)) : ''}`;
    SFX.push({ t: start + t0, cat: 'whoosh', g: 0.2 });
  } else if (T === 'compare') {
    css = `#${id} .cp{position:absolute;top:560px;width:420px;height:540px;${CARD};display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px}
      #${id} .cp .h{font:800 34px 'JetBrains Mono',monospace;letter-spacing:.08em;padding:8px 22px;border-radius:30px}
      #${id} .cp .v{font:900 120px/1 Montserrat;white-space:nowrap}
      #${id} .cp .s{font:700 34px Montserrat;color:#4B4566;text-align:center;padding:0 24px}
      #${id} .vs{position:absolute;top:780px;left:490px;z-index:2;width:100px;height:100px;border-radius:50%;background:#16122B;color:#fff;font:900 40px Montserrat;display:flex;align-items:center;justify-content:center;box-shadow:0 10px 30px rgba(0,0,0,.3)}`;
    const side = (s, k) => `<div class="cp" id="${id}-c${k}" style="left:${k ? 570 : 90}px"><div class="h" style="background:${s.bg || (k ? '#FFE4E4' : '#DDF7E8')};color:${s.fg || (k ? '#D62F2F' : '#0B8A55')}">${esc(s.label)}</div><div class="v" style="font-size:${Math.min(110, Math.floor(470 / Math.max(1, String(s.value).length)))}px;color:${s.fg || (k ? '#D62F2F' : '#0B8A55')}">${esc(s.value)}</div><div class="s">${esc(s.sub || '')}</div></div>`;
    html = side(w.a, 0) + side(w.b, 1) + `<div class="vs" id="${id}-vs">VS</div>`;
    const t = spread(2);
    js = pop(`#${id}-c0`, t[0], '{x:-120,opacity:0,scale:.8}') + pop(`#${id}-vs`, r2((t[0] + t[1]) / 2), '{scale:0,opacity:0}') + pop(`#${id}-c1`, t[1], '{x:120,opacity:0,scale:.8}') +
      `tl.to('#${id}-c1',{x:-8,duration:.06,yoyo:true,repeat:5},${r2(t[1] + 0.4)});`;
    SFX.push({ t: start + t[0], cat: 'pop', g: 0.25 }, { t: start + t[1], cat: 'pop', g: 0.25 });
  } else if (T === 'check') {
    const n = w.items.length, rowH = 112;
    css = box(520, 150 + n * rowH) + `
      #${id} .hd{display:flex;justify-content:space-between;align-items:center;padding:34px 40px 18px;font:800 38px Montserrat}
      #${id} .hd b{font:900 34px Montserrat;color:#fff;background:${P.acc};border-radius:50%;width:64px;height:64px;display:flex;align-items:center;justify-content:center}
      #${id} .ro{display:flex;align-items:center;gap:22px;height:${rowH}px;padding:0 40px;border-top:2px solid #F0EDF8;font:700 40px Montserrat}
      #${id} .ro i{flex:none;width:46px;height:46px;border-radius:14px;border:4px solid #D9D3EE;display:flex;align-items:center;justify-content:center;font:900 30px Montserrat;color:#fff;font-style:normal}
      #${id} .ro span{flex:1}`;
    html = `<div class="wd" id="${id}-wd"><div class="hd"><span>${esc(w.head || '')}</span><b>${n}</b></div>${w.items.map((t, k) => `<div class="ro" id="${id}-r${k}"><i id="${id}-k${k}">✓</i><span>${esc(t)}</span></div>`).join('')}</div>`;
    const t = spread(n);
    js = w.items.map((_, k) => pop(`#${id}-r${k}`, t[k], '{x:80,opacity:0}') + `tl.to('#${id}-k${k}',{backgroundColor:'${w.colors?.[k] || '#16A34A'}',borderColor:'${w.colors?.[k] || '#16A34A'}',duration:.15},${r2(t[k] + 0.25)});`).join('\n      ');
    t.forEach((x) => SFX.push({ t: start + x + 0.25, cat: 'click', g: 0.3 }));
  } else if (T === 'chat') {
    css = `#${id} .in{position:absolute;left:90px;right:90px;top:${w.reply ? 560 : 700}px;height:170px;${CARD};display:flex;align-items:center;padding:0 36px;gap:22px}
      #${id} .in .p{font:400 54px Montserrat;color:#9A94B5}
      #${id} .in .tx{flex:1;font:600 40px/1.25 Montserrat;color:#16122B;white-space:nowrap;overflow:hidden}
      #${id} .in .cur{display:inline-block;width:4px;height:44px;background:${P.acc};vertical-align:middle;margin-left:4px}
      #${id} .in .go{width:86px;height:86px;border-radius:50%;background:${P.acc};color:#fff;font:900 44px Montserrat;display:flex;align-items:center;justify-content:center}
      #${id} .lab{position:absolute;left:90px;top:${w.reply ? 500 : 640}px;font:700 26px 'JetBrains Mono',monospace;letter-spacing:.14em;color:${LT(l.th) ? '#6B6585' : 'rgba(255,255,255,.75)'}}
      #${id} .rp{position:absolute;left:90px;width:760px;top:790px;padding:30px 36px;${CARD};border-bottom-left-radius:10px}
      #${id} .rp .ln{height:22px;border-radius:11px;background:#E7E3F5;margin:14px 0;transform-origin:left}
      #${id} .rp .hl{background:${P.soft};border-left:8px solid ${P.acc};border-radius:10px;padding:14px 18px;font:700 36px/1.3 Montserrat;margin-top:6px}`;
    const txt = w.typed || '';
    html = `<div class="lab" id="${id}-lb">${esc(w.label || 'MESSAGE AI')}</div><div class="in" id="${id}-in"><span class="p">+</span><div class="tx"><span id="${id}-tx"></span><span class="cur" id="${id}-cu"></span></div><div class="go" id="${id}-go">↑</div></div>` +
      (w.reply ? `<div class="rp" id="${id}-rp"><div class="ln" id="${id}-l0" style="width:92%"></div><div class="ln" id="${id}-l1" style="width:74%"></div>${w.answer ? `<div class="hl" id="${id}-hl">${esc(w.answer)}</div>` : `<div class="ln" id="${id}-l2" style="width:84%"></div>`}</div>` : '');
    const tType = 0.45, tDur = Math.min(dur * 0.55, 0.045 * txt.length + 0.3);
    js = pop(`#${id}-in`, 0.15, '{y:80,opacity:0,scale:.9}') + pop(`#${id}-lb`, 0.25, '{opacity:0}') +
      `{const o={n:0},T=${JSON.stringify(txt)};tl.to(o,{n:T.length,duration:${r2(tDur)},ease:'none',onUpdate:()=>{document.getElementById('${id}-tx').textContent=T.slice(0,Math.round(o.n))}},${tType});}
      tl.to('#${id}-cu',{opacity:0,duration:.01,repeat:${Math.floor(dur / 0.5)},yoyo:true,repeatDelay:.25},0);
      tl.to('#${id}-go',{scale:.82,duration:.1,yoyo:true,repeat:1},${r2(tType + tDur + 0.1)});` +
      (w.reply ? pop(`#${id}-rp`, r2(tType + tDur + 0.35), '{y:60,opacity:0,scale:.9}') + [0, 1, 2].map((k) => `tl.fromTo('#${id}-l${k}',{scaleX:0},{scaleX:1,duration:.3,ease:'power2.out'},${r2(tType + tDur + 0.55 + k * 0.2)});`).join('') + (w.answer ? pop(`#${id}-hl`, r2(tType + tDur + 1.0), '{x:-40,opacity:0}') : '') : '');
    SFX.push({ t: start + tType, cat: 'click', g: 0.18 }, { t: start + tType + tDur + 0.1, cat: 'whoosh', g: 0.25 });
  } else if (T === 'ring') {
    const C = 2 * Math.PI * 190;
    css = box(540, 600, 'display:flex;flex-direction:column;align-items:center;justify-content:center') + `
      #${id} svg{width:460px;height:460px;transform:rotate(-90deg)}
      #${id} .rv{position:absolute;top:150px;width:100%;text-align:center;font:900 150px/1 Montserrat;color:#16122B}
      #${id} .ru{position:absolute;top:310px;width:100%;text-align:center;font:800 34px 'JetBrains Mono',monospace;color:#6B6585;letter-spacing:.1em}
      #${id} .rl{font:700 40px Montserrat;color:#4B4566;margin-top:-6px}`;
    html = `<div class="wd" id="${id}-wd"><svg viewBox="0 0 460 460"><circle cx="230" cy="230" r="190" stroke="#EFEBFA" stroke-width="34" fill="none"/><circle id="${id}-arc" cx="230" cy="230" r="190" stroke="${w.color || P.acc}" stroke-width="34" fill="none" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C}"/></svg><div class="rv"><span id="${id}-n">0</span></div><div class="ru">${esc(w.unit || '')}</div><div class="rl">${esc(w.label || '')}</div></div>`;
    const t0 = spread(1)[0], pct = Math.min(1, (w.pct ?? w.value) / 100);
    js = `tl.to('#${id}-arc',{attr:{'stroke-dashoffset':${r2(C * (1 - pct))}},duration:1.2,ease:'power2.out'},${t0});
      {const o={v:0};tl.to(o,{v:${w.value},duration:1.2,ease:'power2.out',onUpdate:()=>{document.getElementById('${id}-n').textContent=o.v.toFixed(${w.dec || 0})}},${t0});}`;
    SFX.push({ t: start + t0, cat: 'whoosh', g: 0.2 });
  } else if (T === 'donut') {
    const C = 2 * Math.PI * 160; let accP = 0;
    const parts = w.parts;
    css = box(520, 720) + `
      #${id} svg{position:absolute;left:50%;top:40px;width:420px;height:420px;margin-left:-210px;transform:rotate(-90deg)}
      #${id} .dc{position:absolute;top:180px;width:100%;text-align:center;font:900 64px Montserrat}
      #${id} .dc small{display:block;font:700 26px 'JetBrains Mono',monospace;color:#6B6585;letter-spacing:.1em}
      #${id} .lg{position:absolute;left:46px;right:46px;top:490px}
      #${id} .li{display:flex;align-items:center;gap:18px;font:700 36px Montserrat;margin:14px 0}
      #${id} .li i{width:30px;height:30px;border-radius:9px;flex:none}
      #${id} .li b{margin-left:auto;font:900 38px Montserrat}`;
    html = `<div class="wd" id="${id}-wd"><svg viewBox="0 0 420 420"><circle cx="210" cy="210" r="160" stroke="#F1EEF9" stroke-width="56" fill="none"/>${parts.map((p, k) => { const s = `<circle id="${id}-p${k}" cx="210" cy="210" r="160" stroke="${p[2]}" stroke-width="56" fill="none" stroke-dasharray="0 ${C}" stroke-dashoffset="${r2(-C * accP)}"/>`; accP += p[1] / 100; return s; }).join('')}</svg><div class="dc">${esc(w.center || '')}<small>${esc(w.centerSub || '')}</small></div>
      <div class="lg">${parts.map((p, k) => `<div class="li" id="${id}-g${k}"><i style="background:${p[2]}"></i><span>${esc(p[0])}</span><b>${esc(p[3] || p[1] + '%')}</b></div>`).join('')}</div></div>`;
    const t = spread(parts.length);
    js = parts.map((p, k) => `tl.to('#${id}-p${k}',{attr:{'stroke-dasharray':'${r2(C * p[1] / 100)} ${r2(C)}'},duration:.6,ease:'power2.out'},${t[k]});` + pop(`#${id}-g${k}`, t[k], '{x:60,opacity:0}')).join('\n      ');
    t.forEach((x) => SFX.push({ t: start + x, cat: 'pop', g: 0.25 }));
  } else if (T === 'bars') {
    const n = w.items.length, mx = Math.max(...w.items.map((x) => x[1]));
    css = box(520, 170 + n * 130) + `
      #${id} .hd{padding:36px 44px 10px;font:800 36px Montserrat;color:#4B4566}
      #${id} .br{display:flex;align-items:center;gap:20px;height:130px;padding:0 44px}
      #${id} .br .lb{width:230px;font:800 36px Montserrat}
      #${id} .br .tr{flex:1;height:58px;border-radius:16px;background:#F1EEF9;overflow:hidden}
      #${id} .br .fl{height:100%;border-radius:16px;transform-origin:left;transform:scaleX(0)}
      #${id} .br .vl{width:170px;text-align:right;font:900 40px Montserrat}`;
    html = `<div class="wd" id="${id}-wd"><div class="hd">${esc(w.head || '')}</div>${w.items.map((x, k) => `<div class="br"><div class="lb">${esc(x[0])}</div><div class="tr"><div class="fl" id="${id}-f${k}" style="width:${Math.max(6, r2((x[1] / mx) * 100))}%;background:${x[3] || P.acc}"></div></div><div class="vl" id="${id}-v${k}">${esc(x[2] ?? x[1])}</div></div>`).join('')}</div>`;
    const t = spread(n);
    js = w.items.map((_, k) => `tl.to('#${id}-f${k}',{scaleX:1,duration:.55,ease:'power3.out'},${t[k]});` + pop(`#${id}-v${k}`, r2(t[k] + 0.3), '{opacity:0,scale:.5}')).join('\n      ');
    t.forEach((x) => SFX.push({ t: start + x, cat: 'whoosh', g: 0.18 }));
  } else if (T === 'timeline') {
    const n = w.items.length;
    css = `#${id} .tl{position:absolute;left:180px;top:560px;width:8px;height:${n * 190 - 60}px;border-radius:4px;background:${LT(l.th) ? '#DAD4EF' : 'rgba(255,255,255,.3)'};transform-origin:top}
      #${id} .ti{position:absolute;left:130px;right:100px;height:150px;display:flex;align-items:center;gap:40px}
      #${id} .ti .dt{width:108px;height:108px;border-radius:50%;background:${P.acc};border:8px solid #fff;flex:none;box-shadow:0 10px 30px rgba(0,0,0,.2)}
      #${id} .ti .cd{flex:1;${CARD};border-radius:26px;padding:24px 30px}
      #${id} .ti .cd b{display:block;font:900 44px Montserrat;color:${P.acc}}
      #${id} .ti .cd span{font:700 34px/1.25 Montserrat}`;
    html = `<div class="tl" id="${id}-ln"></div>` + w.items.map((x, k) => `<div class="ti" id="${id}-t${k}" style="top:${510 + k * 190}px"><div class="dt"></div><div class="cd"><b>${esc(x[0])}</b><span>${esc(x[1])}</span></div></div>`).join('');
    const t = spread(n);
    js = `tl.fromTo('#${id}-ln',{scaleY:0},{scaleY:1,duration:${r2(Math.max(0.6, t[n - 1]))},ease:'none'},.3);` + w.items.map((_, k) => pop(`#${id}-t${k}`, t[k], '{x:100,opacity:0}')).join('');
    t.forEach((x) => SFX.push({ t: start + x, cat: 'pop', g: 0.25 }));
  } else if (T === 'cards') {
    const n = w.items.length, cols = n > 4 ? 3 : 2, cw = cols === 3 ? 270 : 400, chh = cols === 3 ? 300 : 330;
    css = `#${id} .gc{position:absolute;width:${cw}px;height:${chh}px;${CARD};border-radius:30px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;text-align:center;padding:0 16px}
      #${id} .gc .e{font:${cols === 3 ? 100 : 130}px/1 'Noto Color Emoji','Apple Color Emoji',sans-serif}
      #${id} .gc .t{font:800 ${cols === 3 ? 32 : 38}px/1.15 Montserrat}
      #${id} .gc .s{font:700 28px 'JetBrains Mono',monospace;color:${P.acc}}`;
    const gx = (WD - cols * cw - (cols - 1) * 40) / 2;
    html = w.items.map((x, k) => `<div class="gc" id="${id}-g${k}" style="left:${gx + (k % cols) * (cw + 40)}px;top:${540 + Math.floor(k / cols) * (chh + 40)}px"><div class="e">${x[0]}</div><div class="t">${esc(x[1])}</div>${x[2] ? `<div class="s">${esc(x[2])}</div>` : ''}</div>`).join('');
    const t = spread(n);
    js = w.items.map((_, k) => pop(`#${id}-g${k}`, t[k], `{y:80,opacity:0,scale:.6,rotation:${k % 2 ? 6 : -6}}`) + `tl.to('#${id}-g${k}',{rotation:0,duration:.3},${t[k]});`).join('');
    t.forEach((x) => SFX.push({ t: start + x, cat: 'pop', g: 0.25 }));
  } else if (T === 'end') {
    css = `#${id} .ec{position:absolute;left:150px;right:150px;top:560px;height:520px;${CARD};display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px}
      #${id} .ec .av{width:170px;height:170px;border-radius:50%;background:linear-gradient(135deg,${P.acc},${P.hi});display:flex;align-items:center;justify-content:center;font:130px/1 'Noto Color Emoji',sans-serif}
      #${id} .ec .nm{font:900 50px Montserrat}
      #${id} .ec .sb{font:700 32px Montserrat;color:#6B6585}
      #${id} .ec .fo{margin-top:8px;width:420px;height:110px;border-radius:60px;background:${P.acc};color:#fff;font:900 50px Montserrat;display:flex;align-items:center;justify-content:center}
      #${id} .tap{position:absolute;left:640px;top:1000px;width:80px;height:80px;border-radius:50%;background:rgba(20,16,40,.75);box-shadow:0 0 0 12px rgba(20,16,40,.18)}`;
    html = `<div class="ec" id="${id}-ec"><div class="av">${w.emoji || '🚀'}</div><div class="nm">${esc(w.name || HANDLE)}</div><div class="sb">${esc(w.sub || '')}</div><div class="fo" id="${id}-fo">+ FOLLOW</div></div><div class="tap" id="${id}-tap"></div>`;
    const ft = r2(Math.max(0.9, Math.min(dur - 0.8, 1.4)));
    js = pop(`#${id}-ec`, 0.15, '{y:80,opacity:0,scale:.85}') + `tl.fromTo('#${id}-tap',{x:140,y:200,opacity:0},{x:0,y:0,opacity:1,duration:.4,ease:'power2.out'},${ft});
      tl.to('#${id}-tap',{scale:.7,duration:.1,yoyo:true,repeat:1},${r2(ft + 0.45)});tl.to('#${id}-fo',{scale:.93,duration:.1,yoyo:true,repeat:1},${r2(ft + 0.45)});
      tl.to('#${id}-fo',{backgroundColor:'#2B2840',duration:.15},${r2(ft + 0.6)});tl.call(()=>{document.getElementById('${id}-fo').textContent='✓ FOLLOWING'},null,${r2(ft + 0.6)});`;
    SFX.push({ t: start + ft + 0.45, cat: 'click', g: 0.4 }, { t: start + 0.2, cat: 'ding', g: 0.3 });
  } else {   // fact: emoji tile + head + body
    css = box(540, 560, 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px;padding:0 50px;text-align:center') + `
      #${id} .fe{width:220px;height:220px;border-radius:52px;background:${P.soft};display:flex;align-items:center;justify-content:center;font:150px/1 'Noto Color Emoji','Apple Color Emoji',sans-serif}
      #${id} .fh{font:900 58px/1.1 Montserrat}
      #${id} .fb{font:700 36px/1.3 Montserrat;color:#5B5577}
      #${id} .st{position:absolute;right:-24px;top:-30px;padding:12px 26px;border-radius:14px;background:${w.stampBg || '#E8344E'};color:#fff;font:900 36px Montserrat;transform:rotate(8deg);box-shadow:0 10px 24px rgba(0,0,0,.25)}`;
    html = `<div class="wd" id="${id}-wd"><div class="fe" id="${id}-fe">${w.emoji || '✨'}</div><div class="fh">${esc(w.head || '')}</div>${w.body ? `<div class="fb">${esc(w.body)}</div>` : ''}${w.stamp ? `<div class="st" id="${id}-st">${esc(w.stamp)}</div>` : ''}</div>`;
    const t = spread(2);
    js = `tl.fromTo('#${id}-fe',{scale:.2,rotation:-20},{scale:1,rotation:0,duration:.5,ease:'back.out(2.4)'},.3);tl.to('#${id}-fe',{y:-14,duration:.9,yoyo:true,repeat:${Math.max(1, Math.floor(dur / 0.9) - 1)},ease:'sine.inOut'},.8);` +
      (w.stamp ? pop(`#${id}-st`, t[1], '{scale:2.4,opacity:0,rotation:-10}') : '');
    if (w.stamp) SFX.push({ t: start + t[1], cat: 'boing', g: 0.25 });
  }
  if (!/^(compare|chat|timeline|cards|end)$/.test(T)) js = pop(`#${id}-wd`, 0.12, `{y:${pick([90, 120])},opacity:0,scale:${pick([0.85, 0.9])},rotation:${pick([-3, 3, 0])}}`) + js;
  return { css, html, js };
}

function scene(id, dur, css, html, js) {
  return `<template id="${id}-template">
  <div id="${id}" data-composition-id="${id}" data-width="${WD}" data-height="${HT}" data-duration="${r2(dur)}">
    <style>${BASE}
      #${id}{position:absolute;inset:0;font-family:Montserrat,sans-serif;overflow:hidden}
      ${css}
    </style>
    ${html}
    <script>
      const tl = gsap.timeline({ paused: true });
      ${js}
      window.__timelines = window.__timelines || {};
      window.__timelines["${id}"] = tl;
    </script>
  </div>
</template>
`;
}

const files = {}, hosts = [];
let meter = S.meter0 ?? 12;
L.forEach((l, i) => {
  const id = `s${i}`, nxt = L[i + 1];
  const start = i === 0 ? 0 : r2(l.s - 0.12);
  const end = nxt ? r2(nxt.s - 0.12) : D;
  const dur = r2(end - start);
  const dark = !LT(l.th);
  const tc = dark ? '#fff' : '#16122B', em = dark ? P.hi : P.acc;
  const m0 = meter, m1 = Math.min(98, Math.round(meter + (96 - (S.meter0 ?? 12)) / L.length));
  meter = m1;
  SFX.push({ t: Math.max(0, start), cat: 'whoosh', g: 0.3 });
  const wd = widget(id, l, dur, start);
  const css = `${bgCSS(id, l.th)}
    #${id} .top{position:absolute;left:70px;right:70px;top:110px;display:flex;justify-content:space-between;align-items:center}
    #${id} .hn{font:700 28px 'JetBrains Mono',monospace;letter-spacing:.06em;color:${dark ? 'rgba(255,255,255,.85)' : '#4B4566'}}
    #${id} .hn i{display:inline-block;width:16px;height:16px;border-radius:50%;background:${P.acc};margin-right:12px;vertical-align:middle;${dark ? 'box-shadow:0 0 0 4px rgba(255,255,255,.25);' : ''}}
    #${id} .mt{display:flex;align-items:center;gap:14px;padding:12px 20px;border-radius:40px;background:#fff;box-shadow:0 8px 24px rgba(0,0,0,.12);font:800 24px 'JetBrains Mono',monospace;color:#16122B}
    #${id} .mt .tr{width:110px;height:12px;border-radius:6px;background:#ECE8F6;overflow:hidden}
    #${id} .mt .fl{height:100%;width:100%;background:linear-gradient(90deg,${P.acc},#22C55E);transform-origin:left}
    #${id} .hdx{position:absolute;left:60px;right:60px;top:200px;display:flex;flex-direction:column;align-items:center;gap:18px}
    #${id} .tt{text-align:center;font:900 ${(l.t || '').replace(/\*/g, '').length > 22 ? 68 : 80}px/1.08 Montserrat;color:${tc};letter-spacing:-.01em}
    #${id} .tt em{font:italic 600 1.08em 'Playfair Display',serif;color:${em};letter-spacing:0}
    ${S.font === 'bold' ? `#${id} .tt{font:900 ${(l.t || '').replace(/\*/g, '').length > 20 ? 78 : 98}px/1.02 Montserrat;text-transform:uppercase;letter-spacing:-.02em}
    #${id} .tt em{font:inherit;font-style:normal;color:${dark ? '#16122B' : '#fff'};background:${dark ? (S.emBg || '#fff') : P.acc};padding:0 .14em;border-radius:.14em;-webkit-box-decoration-break:clone;box-decoration-break:clone}` : ''}
    #${id} .ch{text-align:center}
    #${id} .ch span{display:inline-block;padding:10px 24px;border-radius:12px;background:${dark ? '#fff' : '#16122B'};color:${dark ? '#16122B' : '#fff'};font:800 26px 'JetBrains Mono',monospace;letter-spacing:.1em}
    #${id} .wm{position:absolute;right:60px;top:1800px;font:700 26px Montserrat;color:${dark ? 'rgba(255,255,255,.55)' : 'rgba(22,18,43,.45)'}}
    ${wd.css}`;
  const html = `${bgHTML(id, l.th)}<div id="${id}-root" style="position:absolute;inset:0">
    <div class="top"><div class="hn"><i></i>${esc(HANDLE.toUpperCase())}</div><div class="mt">${esc(METER)} <div class="tr"><div class="fl" id="${id}-mf"></div></div> <span id="${id}-mv">${m0}</span>%</div></div>
    <div class="hdx"><div class="tt" id="${id}-tt">${ttl(l.t || '')}</div>${l.chip ? `<div class="ch" id="${id}-ch"><span>${esc(l.chip)}</span></div>` : ''}</div>
    ${wd.html}
    <div class="wm">${esc(WM)}</div></div>`;
  const js = `${bgJS(id, l.th, dur)}
    tl.fromTo('#${id}',{opacity:${i ? 0 : 1}},{opacity:1,duration:.14},0);
    tl.fromTo('#${id}-tt',{y:${pick([50, 70])},opacity:0,filter:'blur(14px)'},{y:0,opacity:1,filter:'blur(0px)',duration:.38,ease:'power4.out'},.04);
    ${l.chip ? `tl.fromTo('#${id}-ch',{scale:.5,opacity:0},{scale:1,opacity:1,duration:.28,ease:'back.out(2)'},.3);` : ''}
    tl.fromTo('#${id}-mf',{scaleX:${m0 / 100}},{scaleX:${m1 / 100},duration:${r2(Math.min(1.2, dur * 0.6))},ease:'power2.out'},.3);
    {const o={v:${m0}};tl.to(o,{v:${m1},duration:${r2(Math.min(1.2, dur * 0.6))},ease:'power2.out',onUpdate:()=>{document.getElementById('${id}-mv').textContent=Math.round(o.v)}},.3);}
    ${wd.js}
    ${nxt ? `tl.to('#${id}-root',{x:${pick([-160, 160])},opacity:0,filter:'blur(14px)',duration:.2,ease:'power2.in'},${r2(dur - 0.22)});` : ''}`;
  files[`compositions/${id}.html`] = scene(id, dur, css, html, js);
  hosts.push(`<div id="${id}" class="clip" data-composition-id="${id}" data-composition-src="compositions/${id}.html" data-start="${start}" data-duration="${dur}" data-track-index="1" data-track-kind="graphics"></div>`);
  l.start = start; l.end = end;
});

// ---------- captions: 2–3 word groups; spoken word sits in a white box ----------
const groups = [];
for (const l of L) {
  let g = [];
  l.words.forEach((w, k) => {
    g.push(w);
    if (/[.,!?…—]$/.test(w.t) || g.length >= 3 || k === l.words.length - 1) { groups.push({ w: g, th: l.th }); g = []; }
  });
}
const capHtml = [], capJs = [];
groups.forEach((G, n) => {
  const g = G.w, gs = r2(Math.max(0.1, g[0].st - 0.06)), nx = groups[n + 1];
  const ge = r2(Math.min(nx ? nx.w[0].st - 0.04 : D - 0.3, g[g.length - 1].st + 1.6));
  capHtml.push(`<div class="cg ${LT(G.th) ? 'lt' : ''}" id="cg${n}">${g.map((w, k) => `<span id="cw${n}_${k}">${esc(w.t.replace(/\.\.\.$/, '…'))}</span>`).join(' ')}</div>`);
  capJs.push(`tl.set('#cg${n}',{visibility:'visible'},${gs});tl.fromTo('#cg${n}',{y:24,opacity:0},{y:0,opacity:1,duration:.12,ease:'power3.out'},${gs});`);
  g.forEach((w, k) => {
    const on = r2(Math.max(gs, w.st)), off = r2(k + 1 < g.length ? Math.max(on + 0.08, g[k + 1].st) : ge);
    capJs.push(`tl.set('#cw${n}_${k}',{attr:{class:'on${w.key ? ' k' : ''}'}},${on});tl.set('#cw${n}_${k}',{attr:{class:'done'}},${off});`);
  });
  capJs.push(`tl.set('#cg${n}',{opacity:0,visibility:'hidden'},${ge});`);
});
files['compositions/captions.html'] = `<template id="captions-template">
  <div id="captions" data-composition-id="captions" data-width="${WD}" data-height="${HT}" data-duration="${D}">
    <style>${BASE}
      #captions{position:absolute;inset:0}
      #captions .cg{position:absolute;left:0;right:0;top:1420px;text-align:center;visibility:hidden;font:900 66px/1.25 Montserrat;color:rgba(255,255,255,.55);padding:0 90px}
      #captions .cg.lt{color:rgba(22,18,43,.45)}
      #captions .cg span{display:inline-block;padding:2px 14px;border-radius:12px;margin:0 2px}
      #captions .cg span.done{color:#fff}
      #captions .cg.lt span.done{color:#16122B}
      #captions .cg span.on{background:#fff;color:#16122B;box-shadow:0 8px 24px rgba(0,0,0,.18)}
      #captions .cg.lt span.on{background:#16122B;color:#fff}
      #captions .cg span.on.k{background:${P.hi};color:#16122B}
    </style>
    ${capHtml.join('\n    ')}
    <script>
      const tl = gsap.timeline({ paused: true });
      ${capJs.join('\n      ')}
      window.__timelines = window.__timelines || {};
      window.__timelines["captions"] = tl;
    </script>
  </div>
</template>
`;

files['index.html'] = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>${esc(S.title || 'explainer')}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800;900&family=Playfair+Display:ital,wght@1,600&family=JetBrains+Mono:wght@700;800&display=block" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
    <style>${BASE} html,body{width:${WD}px;height:${HT}px;overflow:hidden;background:#0E0B1C}</style>
  </head>
  <body>
    <div id="main" data-composition-id="main" data-start="0" data-width="${WD}" data-height="${HT}" data-duration="${D}" data-fps="${FPS}">
      ${hosts.join('\n      ')}
      <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="${D}" data-track-index="2" data-track-kind="captions"></div>
      <audio id="mix" class="clip" src="assets/mix.wav" data-start="0" data-duration="${D}" data-track-index="3" data-volume="1"></audio>
      <script>window.__timelines = window.__timelines || {}; window.__timelines["main"] = gsap.timeline({ paused: true });</script>
    </div>
  </body>
</html>
`;
for (const [f, c] of Object.entries(files)) { fs.mkdirSync(path.dirname(path.join(OUT, f)), { recursive: true }); fs.writeFileSync(path.join(OUT, f), c); }
fs.writeFileSync(path.join(OUT, 'sfx.json'), JSON.stringify({ D, lead: LEAD, sfx: SFX.map((x, n) => ({ ...x, n })) }));
console.log(JSON.stringify({ D, lines: L.map((l) => [r2(l.s), r2(l.e), l.th, l.w?.type]), groups: groups.length, whisperWords: W.length }));
