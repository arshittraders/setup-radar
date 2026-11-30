"""Snake Arena shorts v2 — original code-made snake battle (no game footage, no copied skins/logos).
python3 snake/render.py OUT.mp4 SEED [SECONDS]
Seed = new arena, skins, fights, ending. Hook in 1 s, kills on screen (coil traps), glow sprites, particles,
+score popups, combo callouts, leaderboard, slow-mo twist ending. CC0 sfx from ../sfx + code-made beat."""
import sys, os, math, random, subprocess, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]; SEED = int(sys.argv[2]); DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 20
R = random.Random(SEED)
LAND = os.environ.get('FMT') == 'long'          # 16:9 for long episodes; same seed = same fight in both formats
W, H, FPS = (1920, 1080, 30) if LAND else (1080, 1920, 30)
DO_TWIST = os.environ.get('TWIST', '1') != '0'      # 0 = hero survives, round ends with ROUND CLEAR
HERO = os.environ.get('HERO', 'YOU'); ROUND = os.environ.get('ROUND', ''); CTA = os.environ.get('CTA', 'Tum hote to bach jaate? Comment karo')
VOICE = os.environ.get('VOICE', ''); CTA_VOICE = os.environ.get('CTA_VOICE', '0') == '1'; FIRST = os.environ.get('FIRST', '1') == '1'
N = int(DUR * FPS)
WORLD = 2000
HERE = os.path.dirname(os.path.abspath(__file__)); SFX = os.path.join(HERE, '..', 'sfx')
def font(sz, black=True):
    for p in [os.path.join(HERE, 'fonts', 'Poppins-Bold.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
def hsv(h, s, v): return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1, s, v))

# ---------------- sprites (cached) ----------------
_spr = {}
def ball(rgb, r):
    """shaded glossy segment: dark rim, body gradient, specular highlight"""
    r = max(4, int(r)); key = (rgb, r)
    if key in _spr: return _spr[key]
    S = 2 * r + 6; im = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = (S, S); R2 = r * 2
    d.ellipse([c[0] - R2 - 4, c[1] - R2 - 4, c[0] + R2 + 4, c[1] + R2 + 4], fill=tuple(int(v * 0.45) for v in rgb) + (255,))
    for k in range(10, 0, -1):
        f = k / 10; col = tuple(min(255, int(v * (0.75 + 0.35 * (1 - f)))) for v in rgb)
        rr = R2 * f; d.ellipse([c[0] - rr - R2 * 0.12 * (1 - f), c[1] - rr - R2 * 0.12 * (1 - f), c[0] + rr - R2 * 0.12 * (1 - f), c[1] + rr - R2 * 0.12 * (1 - f)], fill=col + (255,))
    hr = R2 * 0.32; hx, hy = c[0] - R2 * 0.38, c[1] - R2 * 0.42
    d.ellipse([hx - hr, hy - hr * 0.7, hx + hr, hy + hr * 0.7], fill=(255, 255, 255, 120))
    im = im.resize((S, S), Image.LANCZOS); _spr[key] = im; return im
def glow(rgb, r):
    r = max(3, int(r)); key = ('g', rgb, r)
    if key in _spr: return _spr[key]
    S = r * 6; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([S / 2 - r * 2.2, S / 2 - r * 2.2, S / 2 + r * 2.2, S / 2 + r * 2.2], fill=rgb + (90,))
    im = im.filter(ImageFilter.GaussianBlur(r * 0.9)); d = ImageDraw.Draw(im)
    d.ellipse([S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r], fill=rgb + (255,))
    d.ellipse([S / 2 - r * 0.45, S / 2 - r * 0.6, S / 2 + r * 0.1, S / 2 - r * 0.05], fill=(255, 255, 255, 170))
    _spr[key] = im; return im

# ---------------- background: dark hex arena ----------------
def hex_tile():
    a = 70; w = int(a * math.sqrt(3)); h = int(a * 3)
    im = Image.new('RGB', (w, h), (18, 22, 34)); d = ImageDraw.Draw(im)
    def hexa(cx, cy):
        pts = [(cx + a * 0.93 * math.cos(math.radians(60 * i + 30)), cy + a * 0.93 * math.sin(math.radians(60 * i + 30))) for i in range(6)]
        d.polygon(pts, fill=(26, 32, 48), outline=(34, 42, 62))
    for cx, cy in ((0, 0), (w, 0), (w / 2, a * 1.5), (0, a * 3), (w, a * 3)): hexa(cx, cy)
    return im
TILE = hex_tile()
BGW = Image.new('RGB', (W + TILE.width * 2, H + TILE.height * 2))
for x in range(0, BGW.width, TILE.width):
    for y in range(0, BGW.height, TILE.height): BGW.paste(TILE, (x, y))
VIGN = Image.new('L', (W, H), 0); dv = ImageDraw.Draw(VIGN)
for k in range(40):
    dv.rectangle([k * W // 120, k * H // 120, W - k * W // 120, H - k * H // 120], outline=int(180 * (1 - k / 40) ** 2), width=10)
VIGN = VIGN.filter(ImageFilter.GaussianBlur(60))

# ---------------- skins ----------------
def skin(hero=False):
    h = R.random()
    st = R.choice(['rainbow', 'neon', 'galaxy']) if hero else R.choice(['stripe', 'dots', 'duo', 'mono', 'candy'])
    return {'st': st, 'h': h, 'h2': (h + R.uniform(0.3, 0.6)) % 1}
def segc(sk, i, t):
    s = sk['st']; q = lambda v: round(v * 12) / 12          # quantise hue => sprite cache hits
    if s == 'rainbow': return hsv(q((sk['h'] + i * 0.03 - t * 0.25) % 1), 0.8, 1)
    if s == 'neon': return hsv(sk['h'], 0.85, 1) if (i // 3) % 2 else (240, 250, 255)
    if s == 'galaxy': return hsv(q(0.72 + 0.1 * ((i // 3) % 3) / 3), 0.75, 0.95 if (i // 2) % 2 else 0.6)
    if s == 'stripe': return hsv(sk['h'], 0.85, 1) if (i // 2) % 3 else hsv(sk['h2'], 0.8, 0.55)
    if s == 'dots': return hsv(sk['h'], 0.6, 1) if i % 4 else (255, 255, 255)
    if s == 'candy': return (255, 255, 255) if (i // 2) % 2 else hsv(sk['h'], 0.8, 1)
    return hsv(sk['h'], 0.8, 1) if (i // 4) % 2 == 0 else hsv(sk['h2'], 0.8, 1)

NAMES = ['Raju_OP', 'ShadowKing', 'Nagin_007', 'BabluGamer', 'TurboTinku', 'Pinky_Pro', 'DesiDragon', 'KobraKaka', 'Gopi_xD', 'SnakeSultan', 'Chotu99', 'MasterJi']
class Snake:
    def __init__(s, x, y, length, sk, hero=False, speed=None, name=''):
        s.x, s.y, s.a = x, y, R.uniform(0, 2 * math.pi); s.len = length; s.sk = sk; s.hero = hero
        s.alive = True; s.sp = speed or (8.0 if hero else R.uniform(5.8, 7.2)); s.target = None; s.boost = 0; s.name = name
        s.trail = [(x - math.cos(s.a) * k, y - math.sin(s.a) * k) for k in range(0, 900, 2)]
    @property
    def r(s): return 16 + min(34, s.len / 40)
    def body(s):
        step = max(5, s.r * 0.5); out = [(s.x, s.y)]; acc = 0
        for i in range(1, len(s.trail)):
            acc += math.dist(s.trail[i], s.trail[i - 1])
            if acc >= step:
                out.append(s.trail[i]); acc = 0
                if len(out) * step > s.len: break
        return out
    def step(s, steer, k):
        s.a += max(-0.14, min(0.14, steer)) * k
        v = s.sp * (1.7 if s.boost > 0 else 1) * k; s.boost -= 1
        s.x += math.cos(s.a) * v; s.y += math.sin(s.a) * v
        if not (60 < s.x < WORLD - 60 and 60 < s.y < WORLD - 60):
            s.a += 0.25 * k; s.x = max(60, min(WORLD - 60, s.x)); s.y = max(60, min(WORLD - 60, s.y))
        s.trail.insert(0, (s.x, s.y))
        if len(s.trail) > 1800: s.trail.pop()
def ang(s, tx, ty):
    d = math.atan2(ty - s.y, tx - s.x) - s.a; return (d + math.pi) % (2 * math.pi) - math.pi

# ---------------- world ----------------
pel = [[R.uniform(0, WORLD), R.uniform(0, WORLD), R.uniform(5, 9), hsv(round(R.random() * 12) / 12, 0.7, 1)] for _ in range(650)]
hero = Snake(WORLD / 2, WORLD / 2, 1300, skin(True), hero=True, name=HERO)
names = R.sample(NAMES, 8)
enemies = []
for i in range(8):
    a = i / 8 * 2 * math.pi + R.uniform(-0.3, 0.3); d = R.uniform(520, 900)
    e = Snake(WORLD / 2 + math.cos(a) * d, WORLD / 2 + math.sin(a) * d, R.uniform(260, 800), skin(), name=names[i]); e.a = a + math.pi * 0.5
    enemies.append(e)
snakes = [hero] + enemies
events, pops, parts = [], [], []
kills = []; combo_txt = None
victim = None; orbit = 0.0
TWIST = DUR - 4.6 if DO_TWIST else DUR + 99; next_kill = 1.2; killer = None; over_t = None; slow = 1.0
title = R.choice(['WAIT FOR THE END', 'END DEKHNA MAT BHOOLNA', 'LAST 3 SECOND DEKHO', 'YEH END KISI NE NAHI SOCHA'])
title = os.environ.get('TITLE') or title
cam = [hero.x, hero.y]; shake = 0.0; flash = 0.0; zoom_s = 0.85

def die(s, t, by_hero):
    s.alive = False
    for (bx, by) in s.body()[::2]:
        pel.append([bx + R.uniform(-10, 10), by + R.uniform(-10, 10), R.uniform(10, 16), segc(s.sk, R.randint(0, 30), t)])
    for _ in range(40):
        a = R.uniform(0, 2 * math.pi); v = R.uniform(4, 16)
        parts.append([s.x, s.y, math.cos(a) * v, math.sin(a) * v, 1.0, segc(s.sk, R.randint(0, 30), t)])
    if by_hero:
        gain = int(s.len * 0.8); pops.append([s.x, s.y, f'+{gain}', 1.0]); kills.append(t)
        events.append((t, 'impact')); events.append((t + 0.05, 'coin'))
def hits(s, o):
    """only the MOUTH counts: the point just in front of s's head must enter o's body (moving into it)"""
    fx, fy = s.x + math.cos(s.a) * s.r * 0.95, s.y + math.sin(s.a) * s.r * 0.95
    for (bx, by) in o.body()[3:]:
        dx, dy = bx - s.x, by - s.y
        if (fx - bx) ** 2 + (fy - by) ** 2 < (o.r * 0.62) ** 2 and dx * math.cos(s.a) + dy * math.sin(s.a) > 0:
            return (bx, by)
    return None

F_TITLE, F_SCORE, F_POP, F_COMBO, F_OVER, F_SUB, F_LB = font(66), font(84), font(64), font(92), font(158), font(54, False), font(30, False)
frames = f'/tmp/snake_frames_{SEED}'; os.makedirs(frames, exist_ok=True)
for f in os.listdir(frames): os.remove(os.path.join(frames, f))
score = int(hero.len)
# ---------------- commentary (separate RNG: never changes the fight) ----------------
RC = random.Random(SEED * 31 + 7); LINES = {}; comm = []; busy = [0.0]; used = set(); was_king = [False]
if VOICE:
    import json as _jj
    for l in _jj.load(open(os.path.join(VOICE, 'lines.json'))): LINES.setdefault(l['cat'], []).append(l)
def say(cat, t, force=False):
    if cat not in LINES: return
    if t < busy[0]:
        if not force or (force is True and busy[0] - t > 1.2): return
        t = busy[0] + 0.05
    pool = [l for l in LINES[cat] if l['file'] not in used] or LINES[cat]
    l = RC.choice(pool); used.add(l['file']); comm.append((t, l)); busy[0] = t + l['dur'] + 0.25
F_CAP = font(58 if LAND else 62)
def caption(d, t):
    cur = [c for c in comm if c[0] <= t < c[0] + c[1]['dur'] + 0.2]
    if not cur: return
    txt = cur[-1][1]['text']; words = txt.split(); lines_, ln = [], ''
    for w_ in words:
        if d.textlength((ln + ' ' + w_).strip(), font=F_CAP) > W * 0.82: lines_.append(ln); ln = w_
        else: ln = (ln + ' ' + w_).strip()
    lines_.append(ln); y = (H - 360 if LAND else H - 560) - 70 * (len(lines_) - 1)
    if LAND and (over_t is not None or (not DO_TWIST and t > DUR - 2.6)): y = 280
    for i, ln in enumerate(lines_):
        lw = d.textlength(ln, font=F_CAP); d.text(((W - lw) / 2, y + i * 72), ln, font=F_CAP, fill=(255, 230, 70), stroke_width=6, stroke_fill=(0, 0, 0))

for fi in range(N):
    t = fi / FPS
    if fi == 12: say('intro' if FIRST or 'round' not in LINES else 'round', t)
    # slow-mo ramp before the crash
    if killer is not None and over_t is None: slow = max(0.3, slow - 0.04)
    elif over_t is not None: slow = min(1.0, slow + 0.05)
    k = slow
    # ---------- AI ----------
    alive_e = [e for e in enemies if e.alive]
    for s in snakes:
        if not s.alive: continue
        if s.hero:
            if t < TWIST:
                if victim is None or not victim.alive:
                    victim = min(alive_e, key=lambda e: math.dist((e.x, e.y), (s.x, s.y))) if alive_e else None; orbit = 0
                if victim is not None:
                    d = math.dist((victim.x, victim.y), (s.x, s.y))
                    if d > 330:
                        lead = 120 + victim.r * 2
                        steer = ang(s, victim.x + math.cos(victim.a) * lead, victim.y + math.sin(victim.a) * lead) * 0.5; s.boost = 2
                    else:   # coil: circle the victim and tighten
                        orbit += 0.09 * k; rad = max(victim.r * 3.2, 300 - orbit * 40)
                        tx, ty = victim.x + math.cos(orbit * 2.2) * rad, victim.y + math.sin(orbit * 2.2) * rad
                        steer = ang(s, tx, ty) * 0.6
                else:
                    nb = min(pel, key=lambda p: (p[0] - s.x) ** 2 + (p[1] - s.y) ** 2); steer = ang(s, nb[0], nb[1]) * 0.3
            else:
                if killer is None:
                    px, py = s.x + math.cos(s.a) * 260, s.y + math.sin(s.a) * 260
                    pa = s.a + math.pi / 2
                    killer = Snake(px - math.cos(pa) * 170, py - math.sin(pa) * 170, 160, skin(), speed=10, name='noob_123'); killer.a = pa
                    killer.trail = [(killer.x - math.cos(pa) * k2, killer.y - math.sin(pa) * k2) for k2 in range(0, 400, 2)]
                    snakes.append(killer); events.append((t, 'whoosh')); say('twist', t, 2)
                steer = 0.0
            s.step(steer, k)
        elif s is killer:
            s.step(0, k)
        else:
            if s is victim and t >= next_kill and t < TWIST:
                hb = hero.body(); bx, by = hb[min(len(hb) - 1, len(hb) // 3)]
                steer = ang(s, bx, by) * 0.6; s.boost = 1          # victim panics straight into the hero's body
            elif s is victim and math.dist((s.x, s.y), (hero.x, hero.y)) < 360:
                steer = ang(s, hero.x, hero.y) * -0.2 + R.uniform(-0.12, 0.12)   # panic
            else:
                if s.target is None or R.random() < 0.02: s.target = R.choice(pel)[:2]
                steer = ang(s, *s.target) * 0.25 + R.uniform(-0.05, 0.05)
            s.step(steer, k)
    # ---------- eat ----------
    for s in snakes:
        if not s.alive: continue
        rr = (s.r + 14) ** 2; keep = []
        for p in pel:
            if (p[0] - s.x) ** 2 + (p[1] - s.y) ** 2 < rr:
                s.len += p[2] * 1.1
                if s.hero and R.random() < 0.12: events.append((t, 'pop'))
            else: keep.append(p)
        pel[:] = keep
    while len(pel) < 600: pel.append([R.uniform(0, WORLD), R.uniform(0, WORLD), R.uniform(5, 9), hsv(round(R.random() * 12) / 12, 0.7, 1)])
    # ---------- collisions ----------
    for s in snakes:
        if not s.alive: continue
        for o in snakes:
            if o is s or not o.alive: continue
            hp = hits(s, o)
            if hp:
                if s.hero and t < TWIST: continue
                if s is killer: continue
                if o.hero and t < next_kill:          # pacing: one kill every ~2.5 s, otherwise the victim swerves away
                    s.a += math.pi * 0.8; continue
                if o.hero: next_kill = t + R.uniform(2.0, 2.8)
                die(s, t, o.hero)
                for _ in range(18):
                    a2 = R.uniform(0, 2 * math.pi); v2 = R.uniform(6, 14)
                    parts.append([hp[0], hp[1], math.cos(a2) * v2, math.sin(a2) * v2, 1.0, (255, 255, 255)])
                if o.hero: shake = 1.0; flash = 0.6
                if s.hero: say('over', t + 0.35, 2); over_t = t; shake = 2.0; flash = 1.0; events.append((t, 'glitch')); events.append((t + 0.3, 'fail'))
                break
    # combos
    recent = [x for x in kills if t - x < 2.2]
    if kills and kills[-1] == t: say('combo' if len(recent) >= 2 and 'combo' in LINES else 'kill', t, True)
    if not was_king[0] and t > 3 and sorted(snakes, key=lambda s: -s.len)[0] is hero: was_king[0] = True; say('king', t)
    if t > 2.5 and t - busy[0] > 3.2 and killer is None and t < min(DUR - 4, TWIST - 2.8) and RC.random() < 0.04: say(RC.choice(['eat', 'chase', 'chase', 'escape']), t)
    if not DO_TWIST and abs(t - (DUR - 3.0)) < 0.5 / FPS: say('clear', t, True); events.append((t, 'riser')); events.append((t + 0.6, 'coin'))
    if CTA_VOICE and abs(t - (min(DUR, (over_t + 2.0) if over_t is not None else DUR) - 2.4)) < 0.5 / FPS: say('cta', t, 2)
    if kills and kills[-1] == t and len(recent) >= 2:
        combo_txt = [('DOUBLE KILL!', 'TRIPLE KILL!', 'MEGA KILL!', 'UNSTOPPABLE!')[min(3, len(recent) - 2)], t]; events.append((t, 'riser'))
    if hero.alive: score = int(hero.len)
    # ---------- camera ----------
    focus = (hero.x, hero.y)
    if killer is not None and over_t is None: focus = ((hero.x + killer.x) / 2, (hero.y + killer.y) / 2)
    cam[0] += (focus[0] - cam[0]) * 0.2; cam[1] += (focus[1] - cam[1]) * 0.2
    zt = 0.95 / (1 + min(0.55, hero.len / 5000))
    if killer is not None and over_t is None: zt *= 1.35
    zoom_s += (zt - zoom_s) * 0.08; z = zoom_s
    shake *= 0.86; flash *= 0.8
    ox = cam[0] - W / 2 / z + R.uniform(-1, 1) * 22 * shake; oy = cam[1] - H / 2 / z + R.uniform(-1, 1) * 22 * shake
    P = lambda x, y: ((x - ox) * z, (y - oy) * z)
    # ---------- draw ----------
    tx = int((ox * z) % TILE.width); ty = int((oy * z) % TILE.height)
    img = BGW.crop((tx, ty, tx + W, ty + H)).convert('RGBA')
    for (x, y, r, c) in pel:
        X, Y = P(x, y)
        if -30 < X < W + 30 and -30 < Y < H + 30:
            g = glow(c, r * z * (1 + 0.12 * math.sin(t * 7 + x))); img.alpha_composite(g, (int(X - g.width / 2), int(Y - g.height / 2)))
    for p in parts:
        p[0] += p[2] * k; p[1] += p[3] * k; p[4] -= 0.03 * k
        if p[4] > 0:
            X, Y = P(p[0], p[1]); g = glow(p[5], 7 * z * p[4] + 2); img.alpha_composite(g, (int(X - g.width / 2), int(Y - g.height / 2)))
    parts[:] = [p for p in parts if p[4] > 0]
    for s in sorted([s for s in snakes if s.alive], key=lambda s: s.hero):
        b = s.body(); rr = s.r * z
        if s.hero:   # neon aura
            for (bx, by) in b[::4]:
                X, Y = P(bx, by); g = glow(segc(s.sk, 0, t), rr * 0.9); img.alpha_composite(g, (int(X - g.width / 2), int(Y - g.height / 2)))
        for i in range(len(b) - 1, -1, -1):
            X, Y = P(*b[i])
            if -100 < X < W + 100 and -100 < Y < H + 100:
                sp = ball(segc(s.sk, i, t), rr); img.alpha_composite(sp, (int(X - sp.width / 2), int(Y - sp.height / 2)))
        X, Y = P(s.x, s.y); d = ImageDraw.Draw(img)
        for side in (-1, 1):
            ex = X + math.cos(s.a + side * 0.62) * rr * 0.55; ey = Y + math.sin(s.a + side * 0.62) * rr * 0.55; er = rr * 0.36
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(255, 255, 255)); pr = er * 0.56
            px, py = ex + math.cos(s.a) * er * 0.38, ey + math.sin(s.a) * er * 0.38
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(15, 15, 20))
        if not s.hero and rr > 8:
            nw = d.textlength(s.name, font=F_LB); d.text((X - nw / 2, Y - rr - 46), s.name, font=F_LB, fill=(255, 255, 255, 200))
    d = ImageDraw.Draw(img)
    # popups
    for p in pops:
        X, Y = P(p[0], p[1]); Y -= (1 - p[3]) * 160; p[3] -= 0.025
        a = int(255 * max(0, min(1, p[3] * 2)))
        tw = d.textlength(p[2], font=F_POP); d.text((X - tw / 2 + 4, Y + 4), p[2], font=F_POP, fill=(0, 0, 0, a)); d.text((X - tw / 2, Y), p[2], font=F_POP, fill=(255, 225, 60, a))
    pops[:] = [p for p in pops if p[3] > 0]
    img = img.convert('RGB')
    if over_t is not None:
        kk = t - over_t; img = img.filter(ImageFilter.GaussianBlur(min(7, kk * 12)))
        img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), min(0.55, kk * 1.2))
    img = Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), img, VIGN)
    if flash > 0.02: img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), flash * 0.35)
    d = ImageDraw.Draw(img)
    # top: title + red progress bar (makes people wait for the end)
    d.rectangle([0, 0, W, 170], fill=(10, 10, 14))
    tw = d.textlength(title, font=F_TITLE); d.text(((W - tw) / 2, 34), title, font=F_TITLE, fill=(255, 255, 255))
    d.rectangle([0, 160, W, 170], fill=(50, 50, 60)); d.rectangle([0, 160, int(W * t / DUR), 170], fill=(255, 50, 70))
    # leaderboard
    board = sorted([s for s in snakes if s.alive or s.hero], key=lambda s: -s.len)[:5]
    d.rounded_rectangle([W - 360, 200, W - 24, 200 + 46 * len(board) + 24], radius=18, fill=(0, 0, 0))
    for i, s in enumerate(board):
        col = (255, 225, 60) if s.hero else (220, 225, 235)
        d.text((W - 344, 214 + i * 46), f'#{i + 1} {s.name[:9]}', font=F_LB, fill=col)
        lv = f'{int(s.len):,}'; lw = d.textlength(lv, font=F_LB); d.text((W - 44 - lw, 214 + i * 46), lv, font=F_LB, fill=col)
    # score + kills
    st = f'{score:,}'; sw = d.textlength(st, font=F_SCORE)
    SY = H - (330 if not LAND else 200); d.text(((W - sw) / 2 + 5, SY + 5), st, font=F_SCORE, fill=(0, 0, 0)); d.text(((W - sw) / 2, SY), st, font=F_SCORE, fill=(255, 255, 255))
    kt = f'KILLS {len(kills)}'; kw = d.textlength(kt, font=F_SUB); d.text(((W - kw) / 2, SY + 95), kt, font=F_SUB, fill=(255, 90, 110))
    if combo_txt and t - combo_txt[1] < 1.3:
        kk = t - combo_txt[1]; fC = font(int(92 * (1.25 - 0.25 * min(1, kk * 5))))
        cw = d.textlength(combo_txt[0], font=fC); y = H * 0.36
        d.text(((W - cw) / 2 + 6, y + 6), combo_txt[0], font=fC, fill=(0, 0, 0)); d.text(((W - cw) / 2, y), combo_txt[0], font=fC, fill=(255, 70, 90))
    if killer is not None and over_t is None:
        wt = 'WAIT...'; ww = d.textlength(wt, font=F_COMBO); d.text(((W - ww) / 2, H * 0.3), wt, font=F_COMBO, fill=(255, 255, 255))
    if over_t is not None:
        kk = t - over_t; txt = 'GAME OVER'; tw = d.textlength(txt, font=F_OVER); x0 = (W - tw) / 2; y0 = H / 2 - 150 + (1 - min(1, kk * 5)) * -260
        for dx, col in ((-9, (255, 40, 90)), (9, (40, 220, 255))): d.text((x0 + dx * (1 + math.sin(kk * 45)), y0), txt, font=F_OVER, fill=col)
        d.text((x0, y0), txt, font=F_OVER, fill=(255, 255, 255))
        sub = R.choice(['Itna bada... noob se haar gaya'] if fi % 1000 else ['Itna bada... noob se haar gaya'])
        sw2 = d.textlength(sub, font=F_SUB); d.text(((W - sw2) / 2, y0 + 210), sub, font=F_SUB, fill=(255, 225, 60))
        if kk > 1.2:
            q = CTA; fq = font(42, False); qw = d.textlength(q, font=fq); d.text(((W - qw) / 2, y0 + 300), q, font=fq, fill=(255, 255, 255))
    if ROUND:
        d.rounded_rectangle([24, 196, 24 + d.textlength(ROUND, font=F_LB) + 40, 250], radius=14, fill=(255, 50, 70)); d.text((44, 205), ROUND, font=F_LB, fill=(255, 255, 255))
    if not DO_TWIST and t > DUR - 2.6:
        kk = t - (DUR - 2.6); txt = 'ROUND CLEAR'; tw = d.textlength(txt, font=F_OVER); y0 = H / 2 - 140 + (1 - min(1, kk * 5)) * -200
        d.text(((W - tw) / 2 + 8, y0 + 8), txt, font=F_OVER, fill=(0, 0, 0)); d.text(((W - tw) / 2, y0), txt, font=F_OVER, fill=(90, 255, 140))
        sub = f'{len(kills)} KILLS  -  {score:,}'; sw2 = d.textlength(sub, font=F_SUB); d.text(((W - sw2) / 2, y0 + 200), sub, font=F_SUB, fill=(255, 225, 60))
        if kk > 1.0: fq = font(42, False); qw = d.textlength(CTA, font=fq); d.text(((W - qw) / 2, y0 + 280), CTA, font=fq, fill=(255, 255, 255))
    caption(d, t)
    img.save(f'{frames}/f{fi:05d}.jpg', quality=90)
    if fi % 90 == 0: print('frame', fi, '/', N, 'len', int(hero.len), 'kills', len(kills), flush=True)

# ---------------- audio ----------------
SR = 44100; mix = np.zeros(int(SR * (DUR + 2)), np.float32)
def load(cat):
    d = os.path.join(SFX, cat); f = os.path.join(d, R.choice(sorted(x for x in os.listdir(d) if x.endswith('.mp3'))))
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
gain = {'pop': 0.22, 'impact': 0.8, 'coin': 0.35, 'whoosh': 0.7, 'glitch': 0.9, 'fail': 0.7, 'riser': 0.5}
last = {}
for (t, kd) in sorted(events):
    if kd == 'pop' and t - last.get(kd, -9) < 0.18: continue
    last[kd] = t; a = load(kd) * gain[kd]; i = int(t * SR); mix[i:i + len(a)] += a[:max(0, len(mix) - i)]
bpm = 140; beat = 60 / bpm; tw_end = (over_t or DUR)
for b in range(int(DUR / beat)):
    t0 = b * beat
    if killer and t0 > TWIST and over_t is None and b % 2: continue
    if over_t and t0 > over_t: break
    n = int(0.14 * SR); e = np.exp(-np.linspace(0, 7, n)); f0 = 50 if b % 4 in (0, 2) else 70
    kick = np.sin(2 * np.pi * f0 * np.arange(n) / SR * (1 + 2 * e)) * e
    mix[int(t0 * SR):int(t0 * SR) + n] += 0.32 * kick
    if b % 2 == 1:
        m = int(0.05 * SR); mix[int(t0 * SR):int(t0 * SR) + m] += 0.06 * np.random.default_rng(b).standard_normal(m) * np.exp(-np.linspace(0, 6, m))
# melodic bed: Am-F-C-G pluck arpeggio on 8ths (code-made, copyright-free); key shifts per seed
root = 220 * 2 ** (R.randint(-2, 2) / 12); prog = [(0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5)]
for e8 in range(int(DUR / (beat / 2))):
    t0 = e8 * beat / 2
    if over_t and t0 > over_t: break
    ch_ = prog[(e8 // 16) % 4]; semi = ch_[[0, 1, 2, 1, 0, 2, 1, 2][e8 % 8]] + (12 if e8 % 8 == 5 else 0)
    f = root * 2 ** (semi / 12); n = int(0.22 * SR); tt = np.arange(n) / SR; env = np.exp(-tt * 14)
    tone = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt) + 0.15 * np.sin(6 * np.pi * f * tt)) * env
    i0 = int(t0 * SR); mix[i0:i0 + n] += 0.07 * tone[:max(0, len(mix) - i0)]
    if e8 % 16 == 0:   # bass note per bar
        fb = root / 2 * 2 ** (ch_[0] / 12); nb = int(beat * 4 * SR * 0.9); tb = np.arange(nb) / SR
        mix[i0:i0 + nb] += (0.12 * np.sin(2 * np.pi * fb * tb) * np.minimum(1, tb * 30) * np.exp(-tb * 0.6))[:max(0, len(mix) - i0)]
if comm:
    mix *= 0.7
    for (t0, l) in comm:
        a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(VOICE, l['file']), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
        i = int(t0 * SR); seg = mix[i:i + len(a)]; seg *= 0.4; seg += a[:len(seg)] * 1.2
mix = np.clip(mix / max(1.0, np.abs(mix).max() * 1.05), -1, 1); mix.tofile(f'/tmp/snake_audio_{SEED}.raw')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{frames}/f%05d.jpg', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', f'/tmp/snake_audio_{SEED}.raw',
                '-t', str(DUR), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', os.environ.get('CRF', '19'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], check=True)
import json as _j
_j.dump({'lines': [(round(t0, 2), l['text']) for t0, l in comm], 'score': score, 'kills': kills, 'twist': next((t for t, k in events if k == 'whoosh'), None), 'over': over_t, 'dur': DUR}, open(OUT + '.json', 'w'))
print('done', OUT, 'kills', len(kills), 'final', score)
