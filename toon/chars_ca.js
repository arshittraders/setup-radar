// Chugli Aunty cast ('ca') — original art, "comic stick-skit" look: thin black stick arms/legs with black glove hands,
// detailed clothes on the torso, big expressive head. G = CHUGLI AUNTY (saree, bun, bindi, kajal eyes), B = RINKI (plain white round head, kurta + dupatta).
// TOON.draw(who, o) — origin = feet centre, total height ≈ 1100 px (drawn at scale 1 on a 1080x1920 frame).
// o: { t, dir (+1 faces right), act (speaking), vis [open,wide,round,lipsClosed,teeth], env, mood, gest, gw (0..1 gesture weight), gt (s into gesture),
//      blink, look {x,y} (-1..1 gaze), react (listener mood), rt (s since reaction started) }
(function (root) {
  const INK = '#1b1714', SW = 7;
  const rad = (d) => d * Math.PI / 180, f1 = (x) => (+x).toFixed(1);
  const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), ease = (x) => { x = cl(x); return x * x * (3 - 2 * x); };
  const P = {
    G: { skin: '#e8be92', skinD: '#c9976a', hair: '#211a17', shoulder: [86, -748], hip: 22, headY: -935, rx: 138, ry: 150 },
    B: { skin: '#ffffff', skinD: '#e9e6e1', hair: null, shoulder: [74, -738], hip: 20, headY: -905, rx: 132, ry: 138 },
  };
  // ---------- stick limbs ----------
  function ik(S, T, a, b, bend) {   // 2-bone IK → [elbow, hand]
    let dx = T[0] - S[0], dy = T[1] - S[1], d = Math.hypot(dx, dy) || 1;
    const dd = cl(d, Math.abs(a - b) + 2, a + b - 2), ux = dx / d, uy = dy / d, base = Math.atan2(uy, ux);
    const al = Math.acos(cl((a * a + dd * dd - b * b) / (2 * a * dd), -1, 1)) * bend;
    const E = [S[0] + a * Math.cos(base + al), S[1] + a * Math.sin(base + al)];
    return [E, [S[0] + ux * dd, S[1] + uy * dd]];
  }
  const stick = (pts, w = 10) => `<path d="M${pts.map((p) => f1(p[0]) + ',' + f1(p[1])).join(' L')}" stroke="${INK}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
  function hand(W, th, kind, side) {   // black glove hand at wrist W, pointing along angle th (radians)
    const c = Math.cos(th), s = Math.sin(th), at = (l, da) => [W[0] + Math.cos(th + da) * l, W[1] + Math.sin(th + da) * l];
    const P0 = at(12, 0), fing = (l, da, w = 8, from = 10) => { const A = at(from, da * 0.4), B = [A[0] + Math.cos(th + da) * l, A[1] + Math.sin(th + da) * l]; return stick([A, B], w); };
    const palm = (rx = 17, ry = 14) => `<ellipse cx="${f1(P0[0])}" cy="${f1(P0[1])}" rx="${rx}" ry="${ry}" transform="rotate(${f1(th * 180 / Math.PI)} ${f1(P0[0])} ${f1(P0[1])})" fill="${INK}"/>`;
    const sd = side || 1;
    if (kind === 'point') return palm(15, 13) + fing(36, 0, 8, 14) + fing(14, -1.3 * sd, 8, 6);
    if (kind === 'palm') return palm(16, 15) + [-0.75, -0.25, 0.22, 0.65].map((a) => fing(22, a * sd, 7, 14)).join('') + fing(16, -1.45 * sd, 7, 6);
    if (kind === 'flat') return palm(20, 13) + [-0.18, 0, 0.18].map((a) => fing(20, a, 7, 16)).join('') + fing(13, -1.1 * sd, 7, 6);
    if (kind === 'beckon') return palm(16, 14) + fing(18, -0.2 * sd, 7, 14) + fing(16, 0.9 * sd, 7, 12);
    return palm(17, 15);   // relaxed mitten
  }
  // arm: shoulder S, hand target T; the elbow solution is picked by preference: 'down' (natural) or 'out' (akimbo / sassy)
  function arm(S, T, pref, kind, side) {
    const A = ik(S, T, 168, 158, 1), B = ik(S, T, 168, 158, -1);
    const sc = (E) => pref === 'out' ? (E[0] - S[0]) * side + 0.2 * (E[1] - S[1]) : (E[1] - S[1]) + 0.35 * (E[0] - S[0]) * side;
    const [E, Hh] = sc(A[0]) >= sc(B[0]) ? A : B, th = Math.atan2(Hh[1] - E[1], Hh[0] - E[0]);
    return stick([S, E, Hh], 10) + hand(Hh, th, kind, side);
  }
  // ---------- gestures: hand targets relative to shoulder, x = "outward" (front arm: toward the other character) ----------
  // each: [front target, front hand, front bend, back target, back hand, back bend]
  const GEST = {
    rest: { f: [[22, 318], 'mit', 'out'], b: [[20, 318], 'mit', 'out'] },
    hip: { b: [[14, 226], 'flat', 'out'] },
    hips: { f: [[14, 226], 'flat', 'out'], b: [[14, 226], 'flat', 'out'] },
    point: { f: [[225, 30], 'point', 'down'] },
    palm: { f: [[175, 120], 'palm', 'down'] },
    chest: { f: [[-78, 112], 'flat', 'down'] },
    beckon: { f: [[44, -96], 'palm', 'down'] },   // hand beside the mouth — gossip whisper
    cheek: { f: [[62, -72], 'flat', 'down'] },   // one hand to the cheek — 'haaye!'
    box: { f: [[165, 70], 'palm', 'down'], b: [[140, 80], 'palm', 'down'] },
    shrug: { f: [[150, 70], 'palm', 'down'], b: [[140, 70], 'palm', 'down'] },
    fold: { f: [[-60, 190], 'mit', 'down'], b: [[-60, 172], 'mit', 'down'] },
  };
  function arms(who, o, dir) {
    const p = P[who], t = o.t || 0, e = o.env || 0;
    const idleB = who === 'G' ? 'hip' : 'rest', idleF = 'rest';
    const g = o.gest && GEST[o.gest] ? o.gest : null, w = ease(o.gw || 0);
    const lerp = (A, B, k) => [A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k];
    const pick = (k, side) => (GEST[k] && GEST[k][side]) || (side === 'b' ? GEST[idleB].b || GEST.rest.b : GEST.rest.f);
    const sway = Math.sin(t * 1.7) * 6;
    const out = [];
    for (const side of ['b', 'f']) {
      const rest = pick(side === 'b' ? idleB : idleF, side), G = g ? pick(g, side) : rest;
      let T = lerp(rest[0], G[0], g && GEST[g][side] ? w : 0);
      const active = g && GEST[g][side] && w > 0.3;
      // beat gestures: the hand punches / lifts on stressed syllables
      if (active && o.act) {
        if (g === 'point') { T = [T[0] + 26 * e - 6, T[1] - 14 * e + Math.sin(t * 9) * 3]; }
        else if (g === 'palm' || g === 'shrug') { T = [T[0] + 10 * e, T[1] - 34 * e + Math.sin(t * 4) * 6]; }
        else if (g === 'box') { T = [T[0] + 22 * Math.sin(o.gt * 5), T[1] - 10 * e]; }
        else if (g === 'chest') { T = [T[0], T[1] - 10 * e]; }
        else if (g === 'beckon') { T = [T[0] + 4 * Math.sin(t * 11), T[1]]; }
      } else T = [T[0] + (side === 'f' ? sway : -sway) * 0.4, T[1]];
      const kind = active ? G[1] : rest[1], pref = active ? G[2] : rest[2];
      const sx = (side === 'f' ? 1 : -1) * dir, S = [sx * p.shoulder[0], p.shoulder[1] + (o.sh || 0)];
      // outward x → world x
      const Tw = [S[0] + sx * T[0], S[1] + T[1]];
      out.push(arm(S, Tw, pref, kind, sx));
    }
    return out.join('');
  }
  // ---------- legs ----------
  function legs(who, o) {
    const p = P[who], sw = Math.sin((o.t || 0) * 1.3) * 3;
    const L = [[-p.hip, -445], [-30 + sw * 0.3, -230], [-34, -12]], R = [[p.hip, -445], [30 + sw * 0.3, -230], [34, -12]];
    const shoe = (x, s) => `<path d="M${x - 10 * s},-14 q${24 * s},-14 ${48 * s},4 q4,10 -6,12 h${-36 * s} q-10,-4 -6,-16z" fill="${INK}"/>`;
    return `<ellipse cx="0" cy="2" rx="130" ry="20" fill="#000" opacity=".18"/>` + stick(L, 10) + stick(R, 10) + shoe(-40, -1) + shoe(40, 1);
  }
  // ---------- clothes ----------
  const hatch = (x0, y0, x1, y1, n, ang = 1, op = 0.18) => { let s = ''; for (let i = 0; i < n; i++) { const x = x0 + (x1 - x0) * (i + 0.5) / n; s += `M${f1(x)},${y0} l${12 * ang},${y1 - y0}`; } return `<path d="${s}" stroke="${INK}" stroke-width="3" opacity="${op}" fill="none"/>`; };
  function torsoG(o, dir) {   // saree: dusty maroon with mustard border, green blouse, pallu over the back shoulder
    const t = o.t || 0, fl = Math.sin(t * 1.9) * 3;
    const S = '#9c3d35', SD = '#7a2c27', BR = '#d6a13c', BL = '#4f7a62';
    const bx = -dir;   // back side (pallu shoulder)
    return `<g>
      <path d="M-104,-570 Q-120,-360 -138,-150 Q0,-128 138,-150 Q120,-360 104,-570 Z" fill="${S}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M-138,-150 Q0,-128 138,-150 L136,-170 Q0,-148 -136,-170Z" fill="${BR}" stroke="${INK}" stroke-width="4"/>
      <path d="M${dir * 14},-560 L${dir * 4},-152 M${dir * 34},-556 L${dir * 30},-154 M${dir * 54},-552 L${dir * 56},-156 M${dir * 74},-548 L${dir * 84},-158" stroke="${SD}" stroke-width="5" fill="none"/>
      ${hatch(-120, -520, -60, -180, 5, 1, 0.13)}
      <path d="M-92,-748 Q0,-772 92,-748 Q108,-690 106,-640 Q0,-612 -106,-640 Q-108,-690 -92,-748Z" fill="${BL}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M-106,-640 Q0,-612 106,-640 Q112,-600 104,-566 Q0,-546 -104,-566 Q-112,-600 -106,-640Z" fill="${o.skin}" stroke="${INK}" stroke-width="${SW}"/>
      <path d="M-58,-598 q10,6 20,0" stroke="${INK}" stroke-width="3" fill="none" opacity=".5"/>
      <path d="M-34,-760 Q0,-722 34,-760" stroke="${INK}" stroke-width="5" fill="${o.skin}"/>
      <path d="M-30,-756 Q0,-700 30,-756" stroke="#2a2420" stroke-width="4" fill="none"/><circle cx="0" cy="-704" r="7" fill="#e0b43c" stroke="${INK}" stroke-width="3"/>
      <path d="M${bx * 96},-760 Q${bx * 40},-700 ${-bx * 30},-640 L${-bx * 112},-560 L${-bx * 100},-520 Q${-bx * 20},-560 ${bx * 40},-610 Q${bx * 90},-660 ${bx * 120},-700 Z" fill="${S}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M${bx * 112},-748 Q${bx * 50},-690 ${-bx * 22},-632 L${-bx * 104},-556" stroke="${BR}" stroke-width="9" fill="none"/>
      <path d="M${bx * 96},-760 Q${bx * 132},-700 ${bx * (128 + fl)},-470 L${bx * (84 + fl)},-470 Q${bx * 96},-640 ${bx * 80},-740Z" fill="${S}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M${bx * (128 + fl)},-470 L${bx * (84 + fl)},-470" stroke="${BR}" stroke-width="12"/>
      ${hatch(-70, -740, 60, -650, 6, -1, 0.1)}
    </g>`;
  }
  function torsoB(o, dir) {   // faded teal kurta with small print, mustard dupatta around the neck
    const t = o.t || 0, fl = Math.sin(t * 2.1) * 3, K = '#6f9aa6', KD = '#4f7884', DU = '#d8a845';
    let dots = ''; for (let y = -700; y < -350; y += 46) for (let x = -80; x <= 80; x += 40) dots += `<circle cx="${x + ((y / 46) % 2 ? 20 : 0)}" cy="${y}" r="5" fill="#f1e6c8" opacity=".75"/>`;
    return `<g>
      <path d="M-82,-742 Q0,-764 82,-742 Q100,-560 118,-330 Q0,-312 -118,-330 Q-100,-560 -82,-742Z" fill="${K}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <g clip-path="url(#kurB)">${dots}</g><defs><clipPath id="kurB"><path d="M-82,-742 Q0,-764 82,-742 Q100,-560 118,-330 Q0,-312 -118,-330 Q-100,-560 -82,-742Z"/></clipPath></defs>
      <path d="M-118,-330 Q0,-312 118,-330 L116,-350 Q0,-332 -116,-350Z" fill="${KD}" stroke="${INK}" stroke-width="4"/>
      <path d="M-30,-752 Q0,-712 30,-752" stroke="${INK}" stroke-width="5" fill="#fff"/><path d="M0,-722 L0,-650" stroke="${KD}" stroke-width="5"/>
      ${hatch(60, -700, 110, -360, 4, 1, 0.14)}
      <path d="M-84,-748 Q0,-690 84,-748 Q100,-728 92,-712 Q0,-650 -92,-712 Q-100,-728 -84,-748Z" fill="${DU}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M-86,-726 Q-104,-600 ${-96 + fl},-470 L${-62 + fl},-466 Q-66,-600 -58,-708Z" fill="${DU}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M86,-726 Q104,-600 ${96 - fl},-470 L${62 - fl},-466 Q66,-600 58,-708Z" fill="${DU}" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
      <path d="M${-96 + fl},-470 L${-62 + fl},-466 M${96 - fl},-470 L${62 - fl},-466" stroke="#a8432f" stroke-width="8"/>
    </g>`;
  }
  // ---------- face ----------
  // eyelid line [outer, inner] (y inside the eye, -1 top .. 1 bottom), plus lower lid
  const LID = { angry: [-0.95, -0.15], suspicious: [-0.25, -0.25], smug: [-0.45, -0.45], tired: [-0.15, -0.2], disgust: [-0.5, -0.3], worried: [-0.3, -0.95], confused: [-0.75, -0.75] };
  const LOW = { suspicious: 0.45, smug: 0.7, disgust: 0.65 };
  // brows [innerDy, outerDy] (px, + = down), per mood
  const BROW = { angry: [24, -10], suspicious: [10, -2], smug: [-4, -16], shock: [-30, -26], worried: [-22, 8], confused: [-26, 6], tired: [6, 6], disgust: [14, -8], happy: [-10, -10], neutral: [0, -2] };
  function eye(id, cx, cy, rx, ry, mood, blink, look, opt) {
    if (blink) return `<path d="M${cx - rx},${cy + 4} Q${cx},${cy + ry * 0.45} ${cx + rx},${cy + 4}" stroke="${INK}" stroke-width="7" fill="none" stroke-linecap="round"/>` + (opt.lash ? `<path d="M${cx + opt.side * rx},${cy + 2} l${opt.side * 14},-8" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>` : '');
    const big = mood === 'shock' ? 1.1 : 1, RX = rx * big, RY = ry * big, pr = mood === 'shock' ? rx * 0.28 : rx * 0.4;
    const px = cx + look.x * RX * 0.42, py = cy + look.y * RY * 0.42 + 2;
    const L = LID[mood], side = opt.side, xo = cx + side * RX, xi = cx - side * RX;
    let lid = '';
    if (L) { const yo = cy + L[0] * RY, yi = cy + L[1] * RY;
      lid = `<path d="M${xo},${yo} L${xi},${yi} L${xi},${cy - RY - 10} L${xo},${cy - RY - 10}Z" fill="${opt.skin}"/><path d="M${xo},${yo} L${xi},${yi}" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`; }
    const lo = LOW[mood]; if (lo) lid += `<path d="M${xo},${cy + lo * RY} Q${cx},${cy + lo * RY - 6} ${xi},${cy + lo * RY} L${xi},${cy + RY + 10} L${xo},${cy + RY + 10}Z" fill="${opt.skin}"/><path d="M${xo},${cy + lo * RY} Q${cx},${cy + lo * RY - 6} ${xi},${cy + lo * RY}" stroke="${INK}" stroke-width="4"/>`;
    const lash = opt.lash ? `<path d="M${cx + side * RX * 0.92},${cy - RY * 0.45} l${side * 16},-12 M${cx + side * RX * 0.65},${cy - RY * 0.82} l${side * 10},-14" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>` : '';
    return `<defs><clipPath id="${id}"><ellipse cx="${cx}" cy="${cy}" rx="${RX}" ry="${RY}"/></clipPath></defs>
      <ellipse cx="${cx}" cy="${cy}" rx="${RX}" ry="${RY}" fill="#fff"/>
      <g clip-path="url(#${id})"><circle cx="${f1(px)}" cy="${f1(py)}" r="${pr}" fill="${INK}"/><circle cx="${f1(px + pr * 0.35)}" cy="${f1(py - pr * 0.4)}" r="${pr * 0.3}" fill="#fff"/>${lid}</g>
      <ellipse cx="${cx}" cy="${cy}" rx="${RX}" ry="${RY}" fill="none" stroke="${INK}" stroke-width="${opt.lash ? 8 : 6}"/>${lash}`;
  }
  function mouth(who, mood, o, cx, y) {
    const lip = who === 'G' ? '#7c2a2f' : INK, lipW = who === 'G' ? 7 : 6, sc = who === 'G' ? 0.82 : 0.74;
    let open = 0, wide = 1, round = 0, mc = 0, fv = 0;
    if (o.act && o.vis) { [open, wide, round, mc, fv] = o.vis; open = Math.min(1, open * 1.3); }
    const g = (inner) => `<g transform="translate(${cx},${y}) scale(${sc})">${inner}</g>`;
    if (mc > 0.55 && open < 0.2) return g(`<path d="M-28,2 Q0,${8 + 4 * mc} 28,2" stroke="${lip}" stroke-width="10" fill="none" stroke-linecap="round"/>`);
    if (open < 0.08 && fv < 0.4) {   // resting mouth by mood
      const R = {
        angry: `<path d="M-30,10 Q0,-8 30,10" />`, smug: `<path d="M-26,4 Q6,14 34,-12" />`, suspicious: `<path d="M-24,4 L22,0" />`,
        confused: `<path d="M-28,6 q14,-12 28,0 q14,12 28,-2" />`, shock: null, worried: `<path d="M-24,8 Q0,-4 24,8" />`, tired: `<path d="M-24,4 L24,4" />`,
        disgust: `<path d="M-30,0 q12,10 24,2 q14,-8 34,-14" />`, happy: `<path d="M-32,-4 Q0,24 32,-4" />`,
      }[mood];
      if (mood === 'shock') return g(`<ellipse cx="0" cy="6" rx="16" ry="20" fill="#4a1016" stroke="${lip}" stroke-width="${lipW}"/>`);
      return g((R || `<path d="M-28,0 Q0,14 28,0" />`).replace('/>', `stroke="${lip}" stroke-width="${lipW + 1}" fill="none" stroke-linecap="round"/>`));
    }
    const W = 42 * wide * (1 - 0.3 * round), H = 10 + 52 * open, cy = open * 8, top = cy - H * 0.42, bot = cy + H * 0.72;
    const sm = mood === 'happy' || mood === 'smug' ? 6 : mood === 'angry' ? -6 : 0;
    const d = round > 0.5 ? `M${-W},${cy} C${-W},${top - 4} ${W},${top - 4} ${W},${cy} C${W},${bot + 4} ${-W},${bot + 4} ${-W},${cy}Z`
      : `M${-W - 4},${cy - sm * 0.4} Q0,${top - sm * 0.4} ${W + 4},${cy - sm * 0.4} Q${W * 0.7},${bot + sm * 0.5} 0,${bot + sm * 0.4} Q${-W * 0.7},${bot + sm * 0.5} ${-W - 4},${cy - sm * 0.4}Z`;
    const id = 'mca' + who;
    const teeth = open > 0.22 && round < 0.6 ? `<rect x="${-W}" y="${top - 2}" width="${2 * W}" height="${Math.min(14, H * 0.3)}" fill="#fff"/>` : '';
    const tfv = fv > 0.4 ? `<rect x="${-W}" y="${top - 2}" width="${2 * W}" height="${H * 0.6}" fill="#fff"/>` : '';
    const tongue = open > 0.35 ? `<ellipse cx="0" cy="${bot - 2}" rx="${W * 0.6}" ry="${H * 0.3}" fill="#d8606a"/>` : '';
    return g(`<defs><clipPath id="${id}"><path d="${d}"/></clipPath></defs><path d="${d}" fill="#4a1016"/><g clip-path="url(#${id})">${teeth}${tfv}${tongue}</g><path d="${d}" fill="none" stroke="${lip}" stroke-width="${lipW}" stroke-linejoin="round"/>`);
  }
  function brows(mood, fx, y, w, lift, dir) {
    const B = BROW[mood] || BROW.neutral, out = [];
    for (const s of [-1, 1]) {   // s: -1 left eye, +1 right eye; inner end near the centre
      const xi = fx + s * 20, xo = fx + s * 98, asym = mood === 'confused' || mood === 'suspicious' ? (s === dir ? -14 : 8) : 0;
      const yi = y + B[0] - lift + asym, yo = y + B[1] - lift + asym;
      out.push(`<path d="M${xi},${yi} Q${(xi + xo) / 2},${Math.min(yi, yo) - 10} ${xo},${yo}" stroke="${INK}" stroke-width="${w}" fill="none" stroke-linecap="round"/>`);
    }
    return out.join('');
  }
  function headG(o, dir, mood) {   // Chugli Aunty
    const p = P.G, fx = dir * 14, sk = p.skin, t = o.t || 0;
    const jh = (x) => `<g transform="rotate(${f1(Math.sin(t * 3 + x) * 8)} ${x} 40)"><path d="M${x},40 L${x},62" stroke="#b0812a" stroke-width="4"/><path d="M${x - 14},62 Q${x},92 ${x + 14},62Z" fill="#e0b43c" stroke="${INK}" stroke-width="4"/><circle cx="${x}" cy="94" r="4" fill="#e0b43c"/></g>`;
    return `<g>
      <circle cx="${-dir * 40}" cy="-150" r="64" fill="${p.hair}" stroke="${INK}" stroke-width="${SW}"/><path d="M${-dir * 80},-170 q40,-30 80,0" stroke="#5a504a" stroke-width="5" fill="none"/>
      <path d="M${-dir * 18},-200 q18,-14 36,0" stroke="#d8a845" stroke-width="6" fill="none"/>
      <ellipse cx="-140" cy="14" rx="20" ry="30" fill="${sk}" stroke="${INK}" stroke-width="${SW}"/><ellipse cx="140" cy="14" rx="20" ry="30" fill="${sk}" stroke="${INK}" stroke-width="${SW}"/>
      ${jh(-142)}${jh(142)}
      <path d="M-136,-10 Q-140,120 -60,150 Q0,168 60,150 Q140,120 136,-10 Q130,-150 0,-152 Q-130,-150 -136,-10Z" fill="${sk}" stroke="${INK}" stroke-width="${SW + 1}"/>
      <path d="M-70,148 Q0,176 70,148" stroke="${p.skinD}" stroke-width="5" fill="none" opacity=".7"/>
      <path d="M-142,10 Q-150,-140 -10,-156 Q130,-160 146,10 Q132,-60 96,-88 Q40,-110 ${fx + 4},-122 Q-40,-110 -96,-88 Q-132,-60 -142,10Z" fill="${p.hair}" stroke="${INK}" stroke-width="${SW}"/>
      <path d="M${fx + 4},-122 L${fx + 2},-156" stroke="#c0392b" stroke-width="8" stroke-linecap="round"/>
      <path d="M-120,-60 Q-90,-110 -30,-130" stroke="#8a8480" stroke-width="5" fill="none" opacity=".8"/>
      ${brows(mood, fx, -62, 11, 10 * (o.env || 0) * (o.act ? 1 : 0) + (o.react === 'shock' ? 10 : 0), dir)}
      <circle cx="${fx}" cy="-40" r="11" fill="#c0392b" stroke="${INK}" stroke-width="3"/>
      ${eye('caGL', fx - 52, 6, 38, 42, mood, o.blink, o.look, { side: -1, lash: 1, skin: sk })}${eye('caGR', fx + 52, 6, 38, 42, mood, o.blink, o.look, { side: 1, lash: 1, skin: sk })}
      <path d="M${fx + dir * 6},34 q${dir * 14},26 ${-dir * 4},34" stroke="${p.skinD}" stroke-width="6" fill="none" stroke-linecap="round"/><circle cx="${fx + dir * 18}" cy="62" r="4" fill="#e0b43c" stroke="${INK}" stroke-width="2"/>
      ${['smug', 'happy'].includes(mood) ? `<ellipse cx="${fx - 86}" cy="70" rx="20" ry="11" fill="#d9776a" opacity=".45"/><ellipse cx="${fx + 86}" cy="70" rx="20" ry="11" fill="#d9776a" opacity=".45"/>` : ''}
      ${mouth('G', mood, o, fx, 100)}
    </g>`;
  }
  function headB(o, dir, mood) {   // Rinki: plain white round head
    const p = P.B, fx = dir * 12;
    return `<g>
      <ellipse cx="0" cy="0" rx="${p.rx}" ry="${p.ry}" fill="#fff" stroke="${INK}" stroke-width="${SW + 1}"/>
      <path d="M${-p.rx + 22},50 Q${-p.rx + 40},110 -40,128" stroke="#d9d4cc" stroke-width="10" fill="none" opacity=".7"/>
      ${brows(mood, fx, -60, 10, 10 * (o.env || 0) * (o.act ? 1 : 0) + (o.react === 'shock' ? 10 : 0), dir)}
      <circle cx="${fx}" cy="-46" r="6" fill="#c0392b"/>
      ${eye('caBL', fx - 46, 0, 36, 40, mood, o.blink, o.look, { side: -1, skin: '#fff' })}${eye('caBR', fx + 46, 0, 36, 40, mood, o.blink, o.look, { side: 1, skin: '#fff' })}
      ${mouth('B', mood, o, fx, 80)}
    </g>`;
  }
  // ---------- whole character ----------
  function draw(who, o = {}) {
    const p = P[who], t = o.t || 0, dir = o.dir || (who === 'G' ? 1 : -1), e = o.act ? (o.env || 0) : 0;
    const mood = o.mood || 'neutral';
    o.skin = p.skin;
    // body sway / breathing / lean toward the listener on stressed words; listener reactions
    let lean = Math.sin(t * 1.25 + (who === 'G' ? 0 : 2)) * 0.9 + (o.act ? dir * 1.4 * e : 0), jump = 0;
    let tilt = Math.sin(t * 1.6 + (who === 'G' ? 1 : 0)) * 2.5, bob = 0;
    if (o.act) { tilt += dir * 3 + Math.sin(t * 5.3) * 3 * (0.4 + e) + (mood === 'angry' ? Math.sin(t * 9) * 2 : 0); bob = -10 * e + Math.sin(t * 7.1) * 2 * e; }
    else bob = Math.sin(t * 2.2) * 2;
    const rt = o.rt || 0;
    if (!o.act && o.react) {
      const k = Math.exp(-rt * 3) * (rt > 0 ? 1 : 0);
      if (o.react === 'shock') { lean -= dir * 4 * k; jump = -16 * Math.sin(Math.min(Math.PI, rt * 8)) * (rt < 0.4 ? 1 : 0); tilt -= dir * 6 * k; }
      if (o.react === 'smug' || o.react === 'disgust') tilt -= dir * 7 * ease(rt / 0.4);
      if (o.react === 'confused' || o.react === 'suspicious') tilt += dir * 9 * ease(rt / 0.5);
      if (o.react === 'angry') { tilt += dir * 4; lean += dir * 2 * ease(rt / 0.4); }
    }
    if (mood === 'smug' && o.act) tilt -= dir * 4;
    const br = 1 + 0.01 * Math.sin(t * 1.9 + (who === 'G' ? 0 : 1.3)), sh = o.act ? -5 * e : 0;
    o.sh = sh;
    const torso = who === 'G' ? torsoG(o, dir) : torsoB(o, dir), head = who === 'G' ? headG(o, dir, mood) : headB(o, dir, mood);
    const neck = who === 'G' ? `<path d="M-22,-790 L-20,-740 L20,-740 L22,-790Z" fill="${p.skin}" stroke="${INK}" stroke-width="${SW}"/>` : `<path d="M-6,-790 L-6,-745 M6,-790 L6,-745" stroke="${INK}" stroke-width="10"/>`;
    const hx = dir * 6, hy = p.headY + bob + sh;
    return `<g transform="translate(0,${f1(jump)}) rotate(${f1(lean)})">${legs(who, o)}
      <g transform="translate(0,-445) scale(1,${br.toFixed(4)}) translate(0,445)">${neck}${torso}</g>
      <g transform="translate(${hx},${f1(hy)}) rotate(${f1(tilt)} 0 ${who === 'G' ? 150 : 138})">${head}</g>
      ${arms(who, o, dir)}</g>`;
  }
  root.TOON = { draw };
})(typeof window !== 'undefined' ? window : module.exports);
