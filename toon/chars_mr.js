// Meerut cast (original art, stick-figure doodle style): BHOLU ('G') = innocent, mustard kurta, round messy hair;
// CHAMPU ('B') = oversmart, tall puff hair + thin moustache, sky-blue tee with red-check gamcha on shoulder.
// Same interface as chars.js: TOON.draw(who, o) — o: { m, blink, mood, pose, dir, t }; origin = feet centre, height ≈ 760.
(function (root) {
  const INK = '#151515', HEAD = '#ffffff';
  const C = { G: { shirt: '#f2b632', shirtD: '#c98f12', pants: '#3d4a5c' }, B: { shirt: '#5cb8ff', shirtD: '#2f8fd8', pants: '#2b2b33' } };
  function eyes(who, mood, blink, look) {
    const lx = look * 12, big = mood === 'shock' ? 1.12 : 1, pr = mood === 'shock' ? 10 : 17, rx = 52 * big, ry = 58 * big;
    if (blink || mood === 'laugh') return `<path d="M-92,-10 q36,-30 72,0 M20,-10 q36,-30 72,0" stroke="${INK}" stroke-width="10" fill="none" stroke-linecap="round"/>`;
    // eyelids: drawn INSIDE each eye (clipped), lid edge slants by mood — never looks like spectacles
    const L = { angry: [-34, -2], grumpy: [-14, -14], smug: [-24, -24], disgust: [-18, -8] }[mood];
    const eye = (cx, side) => {
      const id = `ey${who}${side}`, [outer, inner] = L || [0, 0], xo = cx + side * rx, xi = cx - side * rx;
      const lid = L ? `<g clip-path="url(#${id})"><path d="M${xo},${outer} L${xi},${inner} L${xi},-80 L${xo},-80Z" fill="${HEAD}"/><path d="M${xo},${outer} L${xi},${inner}" stroke="${INK}" stroke-width="7"/></g>` : '';
      return `<defs><clipPath id="${id}"><ellipse cx="${cx}" cy="0" rx="${rx}" ry="${ry}"/></clipPath></defs><ellipse cx="${cx}" cy="0" rx="${rx}" ry="${ry}" fill="#fff"/>
        <circle cx="${cx + 6 + lx}" cy="6" r="${pr}" fill="${INK}"/><circle cx="${cx + 11 + lx}" cy="0" r="${pr * 0.3}" fill="#fff"/>${lid}<ellipse cx="${cx}" cy="0" rx="${rx}" ry="${ry}" fill="none" stroke="${INK}" stroke-width="8"/>`;
    };
    return `<g>${eye(-56, -1)}${eye(56, 1)}</g>`;
  }
  function brows(who, mood, lift = 0) {
    const A = { happy: [-8, -8], smile: [-4, -4], shock: [-22, -22], grumpy: [12, 12], angry: [18, 18], smug: [14, -12], laugh: [-8, -8], disgust: [8, -10], confused: [-20, 12] }[mood] || [0, 0];
    const w = who === 'B' ? 12 : 9, y = -78 - lift;
    return `<path d="M-100,${y - A[0] * 0.4} L-24,${y + A[0]}" stroke="${INK}" stroke-width="${w}" stroke-linecap="round"/><path d="M24,${y + A[1]} L100,${y - A[1] * 0.4}" stroke="${INK}" stroke-width="${w}" stroke-linecap="round"/>`;
  }
  // mouth: viseme-driven when o.vis = [open, wide, round, lipsClosed, teethOnLip]; inside (teeth/tongue) clipped to the lips
  function mouth(who, mood, m, o = {}) {
    const y = 92, laugh = mood === 'laugh', shock = mood === 'shock';
    let open, wide = 1, round = 0, mc = 0, fv = 0;
    if (o.vis) { [open, wide, round, mc, fv] = o.vis; open = Math.min(1, open * 1.3); } else open = Math.max(m, 0);
    if (laugh) { open = Math.max(open, 0.75 + 0.15 * Math.abs(Math.sin((o.t || 0) * 14))); wide = Math.max(wide, 1.2); round = 0; }
    if (shock && !o.vis) { open = Math.max(open, 0.6); round = 0.9; wide = 0.75; }
    const extra = who === 'G' && MAA() ? `<circle cx="-36" cy="${y - 18}" r="12" fill="none" stroke="#f2c230" stroke-width="5"/>` : '';
    const tache = (dy) => who === 'B' ? `<path d="M-38,${y - 40 + dy} q19,-10 38,-2 q19,-8 38,2" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>` : '';
    if (mc > 0.55 && open < 0.2) {   // M/B/P: lips pressed together, slight bulge
      return `<path d="M-26,${y + 2} Q0,${y + 8 + 4 * mc} 26,${y + 2}" stroke="${INK}" stroke-width="11" fill="none" stroke-linecap="round"/>` + tache(0) + extra;
    }
    if (open < 0.08 && fv < 0.4) {   // closed: resting shape by mood
      let s;
      if (mood === 'grumpy' || mood === 'angry') s = `<path d="M-26,${y + 8} Q0,${y - 8} 26,${y + 8}" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`;
      else if (mood === 'smug') s = `<path d="M-24,${y} Q4,${y + 10} 30,${y - 12}" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`;
      else if (mood === 'confused') s = `<path d="M-26,${y + 4} q13,-10 26,0 q13,10 26,-2" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`;
      else s = `<path d="M-30,${y - 4} Q0,${y + 22} 30,${y - 4}" stroke="${INK}" stroke-width="8" fill="none" stroke-linecap="round"/>`;
      return s + tache(0) + extra;
    }
    const W = 40 * wide * (1 - 0.3 * round), H = 8 + 46 * open, jaw = open * 10, cy = y + jaw;
    const smile = (mood === 'happy' || mood === 'laugh' || mood === 'smile') ? 8 : (mood === 'angry' || mood === 'grumpy') ? -6 : 0;
    // lips outline: rounded top lip + deeper lower lip; round vowels pull toward an ellipse
    const top = cy - H * 0.45, bot = cy + H * 0.75;
    const d = round > 0.5
      ? `M${-W},${cy} C${-W},${top - 4} ${W},${top - 4} ${W},${cy} C${W},${bot + 4} ${-W},${bot + 4} ${-W},${cy}Z`
      : `M${-W - 4},${cy - smile * 0.3} Q0,${top - smile * 0.4} ${W + 4},${cy - smile * 0.3} Q${W * 0.7},${bot + smile * 0.5} 0,${bot + smile * 0.4} Q${-W * 0.7},${bot + smile * 0.5} ${-W - 4},${cy - smile * 0.3}Z`;
    const id = 'mc' + who;
    const teethTop = open > 0.22 && round < 0.6 ? `<rect x="${-W}" y="${top - 2}" width="${2 * W}" height="${Math.min(14, H * 0.32)}" fill="#fff"/>` : '';
    const teethFv = fv > 0.4 ? `<rect x="${-W}" y="${top - 2}" width="${2 * W}" height="${H * 0.6}" fill="#fff"/>` : '';
    const tongue = open > 0.35 ? `<ellipse cx="0" cy="${bot - 2}" rx="${W * 0.6}" ry="${H * 0.32}" fill="#e2626f"/>` : '';
    return `<defs><clipPath id="${id}"><path d="${d}"/></clipPath></defs>
      <path d="${d}" fill="#5a1219"/><g clip-path="url(#${id})">${teethTop}${teethFv}${tongue}</g>
      <path d="${d}" fill="none" stroke="${INK}" stroke-width="6" stroke-linejoin="round"/>` + tache(-jaw * 0.2) + extra;
  }
  const MAA = () => typeof window !== 'undefined' && window.MR_MAA;
  const YK = () => typeof window !== 'undefined' && window.MR_YK;   // cast 'yk' (Yaari Ke Kaand): SONU ('G') simple dost, green hoodie, neat side-part · LALLAN ('B') hawabaaz, spiky quiff + shades on head, black jacket + gold chain
  function hair(who, t) {
    if (YK() && who === 'G') return `<path d="M-152,-36 Q-162,-178 0,-188 Q152,-182 154,-40 Q132,-118 44,-128 Q-20,-152 -92,-122 Q-132,-100 -152,-36Z" fill="${INK}"/>
      <path d="M44,-130 Q22,-168 -22,-186" stroke="#fdfdfd" stroke-width="6" fill="none" stroke-linecap="round" opacity=".9"/>`;
    if (YK() && who === 'B') { const sw = Math.sin(t * 3) * 3;
      return `<path d="M-150,-40 Q-166,-150 -104,-182 L${-132 + sw},-262 L-44,-200 L${-14 + sw},-292 L40,-204 L${118 + sw},-268 L104,-182 Q162,-140 152,-40 Q122,-104 62,-112 Q0,-92 -62,-114 Q-112,-100 -150,-40Z" fill="${INK}"/>
      <g transform="translate(0,-172) rotate(-4)"><rect x="-124" y="-28" width="104" height="54" rx="24" fill="#1c3f52" stroke="#e5b52c" stroke-width="7"/><rect x="20" y="-28" width="104" height="54" rx="24" fill="#1c3f52" stroke="#e5b52c" stroke-width="7"/>
        <path d="M-20,-8 Q0,-20 20,-8" stroke="#e5b52c" stroke-width="7" fill="none"/><path d="M-104,-12 l34,0 M40,-12 l34,0" stroke="#9fe7ff" stroke-width="7" stroke-linecap="round"/></g>`; }
    if (who === 'G' && MAA()) return `<path d="M-146,-30 Q-150,-150 0,-170 Q150,-150 146,-30 Q120,-110 0,-118 Q-120,-110 -146,-30Z" fill="${INK}"/><path d="M0,-170 L0,-118" stroke="#444" stroke-width="5"/>
      <path d="M-196,40 Q-190,-200 0,-214 Q190,-200 196,40 Q186,-150 0,-168 Q-186,-150 -196,40Z" fill="#d9362b" stroke="${INK}" stroke-width="7"/>
      <path d="M-186,10 Q-176,-170 0,-186 Q176,-170 186,10" stroke="#f2c230" stroke-width="10" fill="none"/>
      <circle cx="0" cy="-104" r="11" fill="#d9362b"/>`;
    if (who === 'G') return `<path d="M-150,-40 Q-160,-170 -40,-182 Q60,-196 140,-120 Q160,-80 152,-36 Q120,-92 70,-100 Q40,-70 0,-104 Q-40,-72 -80,-102 Q-120,-70 -150,-40Z" fill="${INK}"/>
      <path d="M-10,-182 q20,-40 50,-34" stroke="${INK}" stroke-width="10" fill="none" stroke-linecap="round"/>`;
    const sw = Math.sin(t * 3) * 3;
    return `<path d="M-150,-40 Q-168,-150 -90,-176 Q-40,-196 20,-190 Q${-60 + sw},-250 ${-110 + sw},-262 Q20,-272 90,-226 Q150,-190 152,-40 Q120,-100 70,-112 Q30,-96 -10,-116 Q-60,-96 -150,-40Z" fill="${INK}"/>
      <path d="M-70,-236 Q0,-262 70,-222" stroke="#555" stroke-width="7" fill="none" stroke-linecap="round" opacity=".7"/>`;
  }
  function head(who, o) {
    const look = o.look !== undefined ? o.look : (o.dir || (who === 'G' ? 1 : -1));
    return `<g><ellipse cx="-160" cy="10" rx="22" ry="34" fill="${HEAD}" stroke="${INK}" stroke-width="7"/><ellipse cx="160" cy="10" rx="22" ry="34" fill="${HEAD}" stroke="${INK}" stroke-width="7"/>
      <ellipse cx="0" cy="0" rx="160" ry="170" fill="${HEAD}" stroke="${INK}" stroke-width="9"/>${hair(who, o.t || 0)}
      ${brows(who, o.mood, 10 * (o.env || 0) + (o.react === 'shock' ? 10 : 0))}<g transform="translate(0,-8)">${eyes(who, o.mood, o.blink, look)}</g>${['laugh', 'happy', 'smile'].includes(o.mood) ? `<ellipse cx="-104" cy="60" rx="26" ry="14" fill="#ff8a8a" opacity=".45"/><ellipse cx="104" cy="60" rx="26" ry="14" fill="#ff8a8a" opacity=".45"/>` : ''}${mouth(who, o.mood, o.m || 0, o)}</g>`
  }
  // stick limb: from (x,y), angle a (deg, 0 = straight down), length len, elbow bend b
  function limb(x, y, a, len, b, hand) {
    const r = (d) => d * Math.PI / 180, x1 = x - Math.sin(r(a)) * len * 0.5, y1 = y + Math.cos(r(a)) * len * 0.5, x2 = x1 - Math.sin(r(a + b)) * len * 0.5, y2 = y1 + Math.cos(r(a + b)) * len * 0.5;
    return `<path d="M${x},${y} L${x1.toFixed(1)},${y1.toFixed(1)} L${x2.toFixed(1)},${y2.toFixed(1)}" stroke="${INK}" stroke-width="14" fill="none" stroke-linecap="round" stroke-linejoin="round"/>` +
      (hand === 'shoe' ? `<ellipse cx="${(x2 + (x2 > 0 ? 16 : -16)).toFixed(1)}" cy="${(y2 + 6).toFixed(1)}" rx="30" ry="15" fill="${INK}"/>` : `<circle cx="${x2.toFixed(1)}" cy="${y2.toFixed(1)}" r="${hand === 'open' ? 20 : 16}" fill="${HEAD}" stroke="${INK}" stroke-width="7"/>`);
  }
  function arms(who, o) {
    const t = o.t || 0, dir = o.dir || (who === 'G' ? 1 : -1), pose = o.pose || 'idle';
    let L = 22, R = -22, bl = -10, br = 10, hl = 'fist', hr = 'fist';
    const sw = Math.sin(t * 1.8) * 4;
    if (pose === 'idle') { L += sw; R -= sw; }
    else if (pose === 'talk') {   // beat gestures follow the voice; which hand leads changes line to line
      const g = o.vis ? 0.3 * Math.abs(Math.sin(t * 2.3)) + 0.8 * (o.env || 0) : Math.abs(Math.sin(t * 4.4));
      const alt = o.vis && Math.floor(((o.t || 0) - (o.sinceLine || 0)) * 7) % 2 === 1;
      if ((dir > 0) !== alt) { R = -55 - 70 * g; br = 60 + 20 * g; hr = 'open'; L = 22 + 8 * g; } else { L = 55 + 70 * g; bl = -60 - 20 * g; hl = 'open'; R = -22 - 8 * g; } }
    else if (pose === 'point') { const j = Math.sin(t * 14) * 6; if (dir > 0) { R = -105 + j; br = 0; } else { L = 105 + j; bl = 0; } }
    else if (pose === 'laugh') { L = 150 + Math.sin(t * 22) * 8; R = -150 - Math.sin(t * 22) * 8; bl = 30; br = -30; }
    else if (pose === 'shock') { const j = Math.sin(t * 30) * 5; L = 160 + j; R = -160 - j; bl = br = 0; hl = hr = 'open'; }
    else if (pose === 'shrug') { L = 70; R = -70; bl = -110; br = 110; hl = hr = 'open'; }
    else if (pose === 'wave') { if (dir > 0) { R = -165 + Math.sin(t * 10) * 18; br = 10; hr = 'open'; } else { L = 165 + Math.sin(t * 10) * 18; bl = -10; hl = 'open'; } }
    else if (pose === 'cross') { return `<path d="M-70,40 L60,110 M70,40 L-60,110" stroke="${INK}" stroke-width="14" stroke-linecap="round"/><circle cx="64" cy="112" r="16" fill="${HEAD}" stroke="${INK}" stroke-width="7"/><circle cx="-64" cy="112" r="16" fill="${HEAD}" stroke="${INK}" stroke-width="7"/>`; }
    return limb(-70, 20, L, 230, bl, hl) + limb(70, 20, R, 230, br, hr);
  }
  function body(who, o) {
    const c = C[who], t = o.t || 0, step = (o.pose === 'laugh') ? Math.sin(t * 22) * 8 : 0;
    if (who === 'G' && MAA()) {
      const sw = Math.sin(t * 2) * 4;
      return `<ellipse cx="-34" cy="452" rx="30" ry="14" fill="${INK}"/><ellipse cx="34" cy="452" rx="30" ry="14" fill="${INK}"/>
        <path d="M-74,0 Q0,-18 74,0 L${120 + sw},440 Q0,462 ${-120 + sw},440Z" fill="#2e9e5b" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
        <path d="M${-118 + sw},420 Q0,446 ${118 + sw},420" stroke="#f2c230" stroke-width="14" fill="none"/>
        <path d="M-70,6 L70,230 L46,250 L-74,60Z" fill="#d9362b" stroke="${INK}" stroke-width="6"/><path d="M-66,22 L62,226" stroke="#f2c230" stroke-width="6"/>
        ${arms(who, o)}`;
    }
    const legs = limb(-34, 200, 6 + step, 250, -4, 'shoe') + limb(34, 200, -6 - step, 250, 4, 'shoe');
    if (YK()) {
      const torsoY = who === 'G'
        ? `<path d="M-76,0 Q0,-18 76,0 L94,236 Q0,250 -94,236Z" fill="#3fae6a" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/><path d="M-66,-4 Q0,46 66,-4" stroke="#2a8550" stroke-width="16" fill="none"/>
           <path d="M-16,34 L-20,96 M16,34 L20,96" stroke="#fdfdfd" stroke-width="6" stroke-linecap="round"/><path d="M-56,150 h112 l14,56 h-140z" fill="#2a8550" stroke="${INK}" stroke-width="5"/>`
        : `<path d="M-74,0 Q0,-18 74,0 L80,204 Q0,216 -80,204Z" fill="#fdfdfd" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/>
           <path d="M-36,-4 Q0,74 36,-4" stroke="#e8b923" stroke-width="7" fill="none"/><circle cx="0" cy="64" r="12" fill="#e8b923" stroke="${INK}" stroke-width="4"/>
           <path d="M-74,0 L-30,-6 L-40,40 L-22,206 L-80,204Z" fill="#26262e" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/><path d="M74,0 L30,-6 L40,40 L22,206 L80,204Z" fill="#26262e" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/>
           <path d="M-58,140 h22 M36,140 h22" stroke="#55555f" stroke-width="5"/>`;
      return `${legs}${torsoY}${arms(who, o)}`;
    }
    const torso = who === 'G'
      ? `<path d="M-74,0 Q0,-18 74,0 L92,236 Q0,250 -92,236Z" fill="${c.shirt}" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/><path d="M0,-6 L0,80" stroke="${c.shirtD}" stroke-width="6"/><circle cx="0" cy="30" r="5" fill="${INK}"/><circle cx="0" cy="58" r="5" fill="${INK}"/>`
      : `<path d="M-74,0 Q0,-18 74,0 L80,200 Q0,212 -80,200Z" fill="${c.shirt}" stroke="${INK}" stroke-width="8" stroke-linejoin="round"/><path d="M-30,-8 Q0,24 30,-8" stroke="${INK}" stroke-width="6" fill="none"/>
         <g><path d="M-70,-2 Q-20,20 40,4 L52,40 Q-10,60 -74,34Z" fill="#d93a3a" stroke="${INK}" stroke-width="6"/><path d="M-50,8 L-46,44 M-20,14 L-16,50 M10,10 L14,46 M-72,22 L44,20" stroke="#fff" stroke-width="5" opacity=".85"/>
         <path d="M40,6 L58,130 L34,130 L22,40" fill="#d93a3a" stroke="${INK}" stroke-width="6"/><path d="M30,60 L50,62 M34,95 L54,97" stroke="#fff" stroke-width="5"/></g>`;
    return `${legs}${torso}${arms(who, o)}`;
  }
  function draw(who, o = {}) {
    const t = o.t || 0, talk = (o.m || 0) > 0.1, e = o.env || 0;
    let bob = o.vis !== undefined ? (talk ? -9 * e + Math.sin(t * 3) * 2 : Math.sin(t * 2.2) * 3 + (o.listen ? Math.max(0, Math.sin(t * 2.6)) * 6 : 0)) : Math.sin(t * (talk ? 9 : 2.2)) * (talk ? 5 : 3);
    const dir = o.dir || (who === 'G' ? 1 : -1), pose = o.pose || '';
    let lean = 0, jump = 0, ht = Math.sin(t * (who === 'G' ? 1.6 : 1.1)) * 3;
    if (pose === 'shock') { lean = -8 * dir; jump = -18; ht -= 6 * dir; }
    else if (pose === 'laugh') { lean = Math.sin(t * 24) * 3; jump = -Math.abs(Math.sin(t * 12)) * 18; ht += Math.sin(t * 12) * 7; }
    else if (pose === 'point') { lean = 5 * dir; ht += 4 * dir; }
    else if (pose === 'shrug') ht += 9 * dir;
    else if (pose === 'talk') ht += Math.sin(t * 5.5) * 5 + 3 * dir;
    if (o.mood === 'smug') ht += 6;
    if (o.vis) ht += 6 * e * dir;
    const br = 1 + 0.012 * Math.sin(t * 1.8), sh = o.vis ? -6 * e : 0;   // breathing + shoulders lift on stressed words
    // feet at 0: legs end ≈ y 450 below torso top → torso top at -450; head centre above torso
    return `<g transform="translate(0,${jump}) rotate(${lean})"><g transform="translate(0,-450)"><g transform="translate(0,${sh}) translate(0,450) scale(1,${br.toFixed(4)}) translate(0,-450)">${body(who, o)}</g><g transform="translate(0,${-150 + bob + sh}) rotate(${ht}) scale(0.84)">${head(who, o)}</g></g></g>`;
  }
  root.TOON = { draw };
})(typeof window !== 'undefined' ? window : module.exports);
