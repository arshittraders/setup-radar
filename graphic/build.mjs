// graphic/build.mjs — turns a script + voice timings into a HyperFrames project (HTML → video, Apache-2.0, renders on Actions).
// node build.mjs <script.json> <segs.json> <words.json|-> <amp.json> <outDir>
// Look: dark grid + glow, kinetic titles, a mock UI card per point, audio waveform, word-by-word captions with keyword colour.
import fs from 'fs';
import path from 'path';

const [, , SCRIPT, SEGS, WORDS, AMP, OUT] = process.argv;
const S = JSON.parse(fs.readFileSync(SCRIPT, 'utf8'));
const segs = JSON.parse(fs.readFileSync(SEGS, 'utf8'));
const amp = JSON.parse(fs.readFileSync(AMP, 'utf8'));          // {fps, v:[0..1]} of the voice (voice time)
let W = [];
try { if (WORDS && WORDS !== '-') { const j = JSON.parse(fs.readFileSync(WORDS, 'utf8')); W = (Array.isArray(j) ? j : j.words || []).filter((w) => w && w.start != null); } } catch (e) { W = []; }

const LEAD = 0.25, TAIL = 1.4, WD = 1080, HT = 1920, FPS = 30;
const ACC = S.accent || '#FFD23F', ACC2 = S.accent2 || '#38E1C6';
const vdur = segs[segs.length - 1][1];
const D = +(vdur + LEAD + TAIL).toFixed(2);
const L = S.lines.map((l, i) => ({ ...l, i, s: segs[i][0] + LEAD, e: segs[i][1] + LEAD }));
const r2 = (x) => Math.round(x * 100) / 100;
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, '');

// ---- word times: Whisper word onsets inside each line (mapped by position), else spread by letters ----
for (const l of L) {
  const toks = l.text.split(/\s+/).filter(Boolean);
  const keys = new Set((l.key || []).map(norm));
  const ww = W.filter((w) => w.start + LEAD >= l.s - 0.15 && w.start + LEAD < l.e + 0.1);
  const len = toks.map((t) => Math.max(2, norm(t).length)), tot = len.reduce((a, b) => a + b, 0);
  let acc = 0;
  l.words = toks.map((t, k) => {
    let st;
    if (ww.length >= 2) st = ww[Math.min(ww.length - 1, Math.floor((k * ww.length) / toks.length))].start + LEAD;
    else st = l.s + ((l.e - l.s) * acc) / tot;
    acc += len[k];
    return { t, st: r2(st), key: keys.has(norm(t)) };
  });
  for (let k = 1; k < l.words.length; k++) if (l.words[k].st < l.words[k - 1].st) l.words[k].st = l.words[k - 1].st;
}
const wordAt = (l, re) => { const w = l.words.find((x) => re.test(norm(x.t))); return w ? w.st : null; };

// ---- shared bits ----
const BASE_CSS = `*{box-sizing:border-box;margin:0;padding:0}`;
const bars = (id, n = 26) => `<div id="${id}" class="wave">${Array.from({ length: n }, (_, k) => `<i id="${id}-b${k}"></i>`).join('')}</div>`;
// waveform tweens from the voice amplitude, local to a scene that starts at sceneStart
function waveJS(id, sceneStart, dur, n = 26) {
  const out = [], step = 1 / 10;
  for (let t = 0; t < dur; t += step) {
    const vt = sceneStart + t - LEAD, a = vt < 0 ? 0 : amp.v[Math.min(amp.v.length - 1, Math.floor(vt * amp.fps))] || 0;
    const row = [];
    for (let k = 0; k < n; k++) { const c = 1 - Math.abs(k - (n - 1) / 2) / ((n - 1) / 2); const jit = 0.55 + 0.45 * Math.abs(Math.sin(k * 12.9898 + t * 7.3)); row.push(r2(0.08 + Math.min(1, a * 1.6) * (0.35 + 0.65 * c) * jit)); }
    out.push(row);
  }
  return `{const A=${JSON.stringify(out)};for(let f=0;f<A.length;f++)for(let k=0;k<${n};k++)tl.to('#${id}-b'+k,{scaleY:A[f][k],duration:${step},ease:'none'},${step}*f);}`;
}
function scene(id, dur, css, html, js) {
  return `<template id="${id}-template">
  <div id="${id}" data-composition-id="${id}" data-width="${WD}" data-height="${HT}" data-duration="${r2(dur)}">
    <style>${BASE_CSS}
      #${id}{position:absolute;inset:0;font-family:Montserrat,sans-serif;color:#fff;overflow:hidden}
      #${id} .wave{position:absolute;left:150px;right:150px;height:180px;display:flex;align-items:center;justify-content:space-between}
      #${id} .wave i{display:block;width:16px;height:180px;border-radius:8px;background:linear-gradient(${ACC},${ACC2});transform:scaleY(.08);box-shadow:0 0 18px ${ACC}55}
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
// whip in (slide + blur) at 0, whip out before the end
const whip = (sel, dur) => `tl.fromTo('${sel}',{x:160,opacity:0,filter:'blur(14px)'},{x:0,opacity:1,filter:'blur(0px)',duration:.32,ease:'power3.out'},0);
      tl.to('${sel}',{x:-160,opacity:0,filter:'blur(14px)',duration:.22,ease:'power2.in'},${r2(Math.max(0.4, dur - 0.24))});`;

const files = {}, hosts = [], sfx = [];
L.forEach((l, i) => {
  const id = `s${i}`, nxt = L[i + 1];
  const start = i === 0 ? 0 : r2(l.s - 0.12);
  const end = nxt ? r2(nxt.s - 0.12) : D;
  const dur = r2(end - start);
  const rel = (t) => r2(Math.max(0.05, (t ?? start + 0.3) - start));
  sfx.push({ t: Math.max(0, start), cat: 'whoosh', n: i, g: 0.35, lead: 0.22 });
  let css = '', html = '', js = '';
  if (l.scene === 'hook') {
    css = `#${id} .tag{position:absolute;top:340px;width:100%;text-align:center}
      #${id} .tag span{display:inline-block;padding:14px 34px;border:3px solid ${ACC2};border-radius:60px;font:800 38px Montserrat;letter-spacing:.18em;color:${ACC2}}
      #${id} .big{position:absolute;top:430px;width:100%;text-align:center;font:400 520px/1 'Archivo Black';color:${ACC};text-shadow:0 0 60px ${ACC}88,0 0 140px ${ACC}44}
      #${id} .sub{position:absolute;top:970px;width:100%;text-align:center;font:900 92px/1.05 Montserrat;letter-spacing:.02em}
      #${id} .sub span{display:inline-block}
`;
    const sub = (l.sub || '').split(' ').map((w, k) => `<span id="${id}-w${k}">${esc(w)}&nbsp;</span>`).join('');
    html = `<div id="${id}-root"><div class="tag" id="${id}-tag"><span>BUSINESS HACK</span></div><div class="big" id="${id}-big">${esc(l.big || '')}</div><div class="sub">${sub}</div></div>`;
    js = `tl.fromTo('#${id}-big',{scale:.9},{scale:1,duration:.5,ease:'back.out(2)'},0);
      tl.fromTo('#${id}-big',{rotation:-4},{rotation:0,duration:.6,ease:'power2.out'},0);
      tl.fromTo('#${id}-tag',{y:-40,opacity:0},{y:0,opacity:1,duration:.35,ease:'power3.out'},.15);
      ${(l.sub || '').split(' ').map((w, k) => `tl.fromTo('#${id}-w${k}',{y:60,opacity:0,filter:'blur(10px)'},{y:0,opacity:1,filter:'blur(0px)',duration:.3,ease:'power3.out'},${r2(0.35 + k * 0.12)});`).join('\n      ')}
      tl.fromTo('#${id}-big',{scale:1},{scale:1.08,duration:.25,yoyo:true,repeat:1,ease:'power1.inOut'},${rel(wordAt(l, /^teen$/))});
      tl.to('#${id}-root',{y:-120,opacity:0,filter:'blur(12px)',duration:.22,ease:'power2.in'},${r2(dur - 0.24)});`;
  } else if (l.scene === 'tool') {
    css = `#${id} .lab{position:absolute;top:330px;width:100%;text-align:center;font:700 34px 'JetBrains Mono',monospace;letter-spacing:.3em;color:${ACC2}}
      #${id} .name{position:absolute;top:378px;width:100%;text-align:center;font:900 132px/1.05 Montserrat}
      #${id} .name b{color:${ACC}}
      #${id} .card{position:absolute;left:150px;right:150px;top:560px;height:450px;border-radius:36px;background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.14);box-shadow:0 30px 80px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.12);overflow:hidden}
      #${id} .bar{height:64px;display:flex;align-items:center;gap:12px;padding:0 26px;background:rgba(255,255,255,.06);font:700 28px Montserrat;color:#cfd6e4}
      #${id} .bar i{width:16px;height:16px;border-radius:50%;background:#ff5f57;display:inline-block}#${id} .bar i+i{background:#febc2e}#${id} .bar i+i+i{background:#28c840}
      #${id} .msg{position:absolute;max-width:600px;padding:20px 26px;border-radius:26px;font:600 32px/1.3 Montserrat}
      #${id} .me{right:28px;top:96px;background:${ACC};color:#111;border-bottom-right-radius:8px}
      #${id} .ai{left:28px;top:220px;background:rgba(255,255,255,.1);border-bottom-left-radius:8px;width:520px}
      #${id} .ln{height:18px;border-radius:9px;background:rgba(255,255,255,.35);margin:10px 0;transform-origin:left}
      #${id} .grid{position:absolute;left:28px;right:28px;top:92px;bottom:28px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px}
      #${id} .tile{border-radius:22px;display:flex;align-items:flex-end;padding:18px;font:800 30px Montserrat;color:#111}
      #${id} .chips{position:absolute;top:1036px;width:100%;display:flex;justify-content:center;gap:18px}
      #${id} .chip{padding:14px 28px;border-radius:50px;background:rgba(56,225,198,.12);border:2px solid ${ACC2};font:800 34px Montserrat;color:#fff}`;
    const nm = esc(l.name).replace(/AI$/, '<b>AI</b>');
    let ui = '';
    if (l.ui === 'grid') {
      const cols = ['#FFD23F', '#38E1C6', '#FF7AB6', '#8B9CFF', '#FF9F43', '#7CFF8B'];
      ui = `<div class="bar"><i></i><i></i><i></i>&nbsp; Design</div><div class="grid">${(l.items || []).concat(['', '', '']).slice(0, 6).map((t, k) => `<div class="tile" id="${id}-t${k}" style="background:${cols[k]}">${esc(t)}</div>`).join('')}</div>`;
    } else {
      const head = l.ui === 'whatsapp' ? 'Chat · AI assistant' : 'AI Chat';
      const q = l.ui === 'whatsapp' ? 'Diwali offer ka idea do?' : 'Diwali sale ka post likho';
      ui = `<div class="bar"><i></i><i></i><i></i>&nbsp; ${head}</div><div class="msg me" id="${id}-q">${q}</div><div class="msg ai" id="${id}-a">${[1, 0.8, 0.92, 0.6].map((w, k) => `<div class="ln" id="${id}-l${k}" style="width:${w * 100}%"></div>`).join('')}</div>`;
    }
    html = `<div id="${id}-root"><div class="lab" id="${id}-lab">TOOL ${esc(l.n)}</div><div class="name" id="${id}-name">${nm}</div><div class="card" id="${id}-card">${ui}</div>
      <div class="chips">${(l.items || []).map((t, k) => `<div class="chip" id="${id}-c${k}">${esc(t)}</div>`).join('')}</div></div>`;
    const keyT = (l.key || []).slice(1).map((k) => wordAt(l, new RegExp('^' + norm(k))));
    js = `tl.fromTo('#${id}-lab',{y:-30,opacity:0},{y:0,opacity:1,duration:.3,ease:'power3.out'},.05);
      tl.fromTo('#${id}-name',{x:200,opacity:0,filter:'blur(16px)'},{x:0,opacity:1,filter:'blur(0px)',duration:.4,ease:'power4.out'},.12);
      tl.fromTo('#${id}-card',{y:80,opacity:0,scale:.94},{y:0,opacity:1,scale:1,duration:.45,ease:'power3.out'},.3);
      ${l.ui === 'grid'
        ? [0, 1, 2, 3, 4, 5].map((k) => `tl.fromTo('#${id}-t${k}',{scale:.3,opacity:0},{scale:1,opacity:1,duration:.3,ease:'back.out(2)'},${r2(0.55 + k * 0.18)});`).join('\n      ')
        : `tl.fromTo('#${id}-q',{scale:.6,opacity:0,transformOrigin:'100% 100%'},{scale:1,opacity:1,duration:.3,ease:'back.out(2)'},.6);
      tl.fromTo('#${id}-a',{scale:.6,opacity:0,transformOrigin:'0% 100%'},{scale:1,opacity:1,duration:.3,ease:'back.out(2)'},1.1);
      ${[0, 1, 2, 3].map((k) => `tl.fromTo('#${id}-l${k}',{scaleX:0},{scaleX:1,duration:.35,ease:'power2.out'},${r2(1.3 + k * 0.28)});`).join('\n      ')}`}
      ${(l.items || []).map((t, k) => { const at = rel(keyT[k] ?? start + 0.9 + k * 0.6); sfx.push({ t: start + at, cat: 'pop', n: i * 3 + k, g: 0.28 }); return `tl.fromTo('#${id}-c${k}',{y:40,scale:.5,opacity:0},{y:0,scale:1,opacity:1,duration:.28,ease:'back.out(2.5)'},${at});`; }).join('\n      ')}
      tl.to('#${id}-root',{x:-180,opacity:0,filter:'blur(14px)',duration:.22,ease:'power2.in'},${r2(dur - 0.24)});`;
  } else {   // end
    css = `#${id} .stamp{position:absolute;top:400px;width:100%;text-align:center;font:400 150px/1 'Archivo Black';color:${ACC};text-shadow:0 0 50px ${ACC}77}
      #${id} .s2{position:absolute;top:580px;width:100%;text-align:center;font:900 70px Montserrat}
      #${id} .wave{top:700px;opacity:.85}
      #${id} .fol{position:absolute;top:960px;left:50%;width:520px;margin-left:-260px;height:120px;border-radius:70px;background:#ff2d55;display:flex;align-items:center;justify-content:center;font:900 54px Montserrat;letter-spacing:.06em;box-shadow:0 0 50px #ff2d5577}
      #${id} .tap{position:absolute;top:1010px;left:640px;width:70px;height:70px;border-radius:50%;background:rgba(255,255,255,.85);box-shadow:0 0 0 10px rgba(255,255,255,.25)}`;
    html = `<div id="${id}-root"><div class="stamp" id="${id}-st">100% FREE</div><div class="s2" id="${id}-s2">Kal se shuru karo!</div>${bars(id + '-wv')}<div class="fol" id="${id}-fol">+ FOLLOW</div><div class="tap" id="${id}-tap"></div></div>`;
    const ft = rel(wordAt(l, /^follow/) ?? start + 2);
    sfx.push({ t: start + 0.3, cat: 'ding', n: 2, g: 0.35 }); sfx.push({ t: start + ft + 0.35, cat: 'click', n: 1, g: 0.4 });
    js = `tl.fromTo('#${id}-st',{scale:2.2,opacity:0,rotation:-8},{scale:1,opacity:1,rotation:-3,duration:.35,ease:'power4.out'},.2);
      tl.fromTo('#${id}-s2',{y:40,opacity:0},{y:0,opacity:1,duration:.35,ease:'power3.out'},.55);
      ${waveJS(id + '-wv', start, dur)}
      tl.fromTo('#${id}-fol',{scale:0,opacity:0},{scale:1,opacity:1,duration:.4,ease:'back.out(2)'},${r2(Math.max(0.8, ft - 0.5))});
      tl.fromTo('#${id}-tap',{x:120,y:160,opacity:0},{x:0,y:0,opacity:1,duration:.4,ease:'power2.out'},${r2(ft - 0.1)});
      tl.to('#${id}-tap',{scale:.7,duration:.1,yoyo:true,repeat:1},${r2(ft + 0.3)});
      tl.to('#${id}-fol',{scale:.93,duration:.1,yoyo:true,repeat:1},${r2(ft + 0.3)});
      tl.to('#${id}-fol',{backgroundColor:'#2b2f3a',duration:.15},${r2(ft + 0.42)});`;
  }
  files[`compositions/${id}.html`] = scene(id, dur, css, html, js);
  hosts.push(`<div id="${id}" class="clip" data-composition-id="${id}" data-composition-src="compositions/${id}.html" data-start="${start}" data-duration="${dur}" data-track-index="1" data-track-kind="graphics"></div>`);
});

// ---- captions: groups of 2–4 words, one at a time, spoken word lights up, keywords in accent ----
const groups = [];
for (const l of L) {
  let g = [];
  l.words.forEach((w, k) => {
    g.push(w);
    const brk = /[.,!?…]$/.test(w.t) || g.length >= 3 || k === l.words.length - 1;
    if (brk) { groups.push(g); g = []; }
  });
}
const capHtml = [], capJs = [];
groups.forEach((g, n) => {
  const gs = r2(Math.max(0.1, g[0].st - 0.06));
  const nx = groups[n + 1];
  const ge = r2(Math.min(nx ? nx[0].st - 0.04 : D - 0.3, g[g.length - 1].st + 1.6));
  capHtml.push(`<div class="cg" id="cg${n}">${g.map((w, k) => `<span id="cw${n}_${k}" class="${w.key ? 'k' : ''}">${esc(w.t.replace(/\.\.\.$/, '…'))}</span>`).join(' ')}</div>`);
  capJs.push(`tl.set('#cg${n}',{visibility:'visible'},${gs});tl.fromTo('#cg${n}',{y:30,opacity:0},{y:0,opacity:1,duration:.14,ease:'power3.out'},${gs});`);
  g.forEach((w, k) => capJs.push(`tl.fromTo('#cw${n}_${k}',{opacity:.38,scale:1},{opacity:1,scale:${w.key ? 1.14 : 1.04},duration:.12,ease:'power2.out'},${r2(Math.max(gs, w.st))});`));
  capJs.push(`tl.to('#cg${n}',{opacity:0,duration:.1,ease:'power2.in'},${r2(Math.max(gs + 0.2, ge - 0.1))});tl.set('#cg${n}',{opacity:0,visibility:'hidden'},${ge});`);
});
files['compositions/captions.html'] = `<template id="captions-template">
  <div id="captions" data-composition-id="captions" data-width="${WD}" data-height="${HT}" data-duration="${D}">
    <style>${BASE_CSS}
      #captions{position:absolute;inset:0}
      #captions .cg{position:absolute;left:0;right:0;top:1150px;text-align:center;visibility:hidden;font:900 70px/1.15 Montserrat;color:#fff;text-shadow:0 6px 0 rgba(0,0,0,.55),0 0 30px rgba(0,0,0,.6);padding:0 120px}
      #captions .cg span{display:inline-block;transform-origin:50% 80%;margin:0 .12em}
      #captions .cg span.k{color:${ACC}}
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

// ---- root ----
const index = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>${esc(S.title || 'graphic')}</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
    <style>${BASE_CSS}
      html,body{width:${WD}px;height:${HT}px;overflow:hidden;background:#070a12}
      #bg{position:absolute;inset:0;background:radial-gradient(1200px 900px at 50% 38%,#16203a 0%,#0b0f1c 55%,#06080f 100%)}
      #grid{position:absolute;inset:-200px;background-image:linear-gradient(rgba(255,255,255,.045) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.045) 2px,transparent 2px);background-size:90px 90px}
      #glow1{position:absolute;width:900px;height:900px;left:-200px;top:200px;border-radius:50%;background:radial-gradient(${ACC}33,transparent 65%)}
      #glow2{position:absolute;width:1000px;height:1000px;left:400px;top:900px;border-radius:50%;background:radial-gradient(${ACC2}2a,transparent 65%)}
      #prog{position:absolute;left:0;top:0;height:10px;width:${WD}px;background:linear-gradient(90deg,${ACC},${ACC2});transform-origin:left;transform:scaleX(0)}
      #gw{position:absolute;left:120px;right:120px;top:1330px;height:220px;display:flex;align-items:center;justify-content:space-between;opacity:.5}
      #gw i{display:block;width:14px;height:220px;border-radius:7px;background:linear-gradient(${ACC},${ACC2});transform:scaleY(.06)}
      #wm{position:absolute;right:60px;top:1780px;font:700 28px Montserrat;color:rgba(255,255,255,.5)}
    </style>
  </head>
  <body>
    <div id="main" data-composition-id="main" data-start="0" data-width="${WD}" data-height="${HT}" data-duration="${D}" data-fps="${FPS}">
      <div id="bgwrap" class="clip" data-start="0" data-duration="${D}" data-track-index="0" style="position:absolute;inset:0">
        <div id="bg"></div><div id="grid"></div><div id="glow1"></div><div id="glow2"></div><div id="prog"></div>${bars('gw', 34).replace('class="wave"', '')}<div id="wm">© Studio Kiwtech</div>
      </div>
      ${hosts.join('\n      ')}
      <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="${D}" data-track-index="2" data-track-kind="captions"></div>
      <audio id="mix" class="clip" src="assets/mix.wav" data-start="0" data-duration="${D}" data-track-index="3" data-volume="1"></audio>
      <script>
        window.__timelines = window.__timelines || {};
        const tl = gsap.timeline({ paused: true });
        tl.fromTo('#grid',{y:0},{y:90,duration:${D},ease:'none'},0);
        tl.fromTo('#glow1',{x:0,y:0},{x:260,y:-140,duration:${D},ease:'sine.inOut'},0);
        tl.fromTo('#glow2',{x:0,y:0},{x:-300,y:-260,duration:${D},ease:'sine.inOut'},0);
        tl.fromTo('#prog',{scaleX:0},{scaleX:1,duration:${D},ease:'none'},0);
        ${waveJS('gw', 0, L[L.length - 1].s - 0.12, 34)}
        tl.to('#gw',{opacity:0,duration:.3},${r2(L[L.length - 1].s - 0.3)});
        window.__timelines["main"] = tl;
      </script>
    </div>
  </body>
</html>
`;
files['index.html'] = index;
for (const [f, c] of Object.entries(files)) { fs.mkdirSync(path.dirname(path.join(OUT, f)), { recursive: true }); fs.writeFileSync(path.join(OUT, f), c); }
fs.writeFileSync(path.join(OUT, 'sfx.json'), JSON.stringify({ D, lead: LEAD, sfx }));
console.log(JSON.stringify({ D, lines: L.map((l) => [r2(l.s), r2(l.e)]), groups: groups.length, whisperWords: W.length }));
