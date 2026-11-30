"""Snake Arena shorts — original code-made snake battle (no game footage, no copied skins/logos).
python3 snake/render.py OUT.mp4 SEED [SECONDS]
Every seed = different arena, skins, fights and ending. CC0 sfx from ../sfx. Frames: PIL, 2x supersampled."""
import sys, os, math, random, subprocess, json, colorsys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]; SEED = int(sys.argv[2]); DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 22
R = random.Random(SEED)
W, H, SS, FPS = 1080, 1920, 2, 30
WW, WH = W * SS, H * SS
N = int(DUR * FPS)
WORLD = 2600
HERE = os.path.dirname(os.path.abspath(__file__)); SFX = os.path.join(HERE, '..', 'sfx')
FONT = next((p for p in ['/usr/share/fonts/truetype/google-fonts/Poppins-Black.ttf', '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf',
                         '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if os.path.exists(p)))

def hsv(h, s, v): return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1, s, v))

# ---------- skins: original patterns ----------
def make_skin(kind):
    h = R.random()
    if kind == 'hero':
        style = R.choice(['rainbow', 'mono', 'galaxy'])
    else:
        style = R.choice(['stripe', 'dots', 'duo', 'mono', 'rainbow'])
    return {'style': style, 'h': h, 'h2': (h + R.uniform(0.25, 0.6)) % 1}

def seg_color(sk, i, t):
    s = sk['style']
    if s == 'rainbow': return hsv(sk['h'] + i * 0.035 - t * 0.2, 0.75, 1)
    if s == 'mono': return (245, 245, 245) if (i // 3) % 2 == 0 else (60, 62, 70)
    if s == 'galaxy': return hsv(0.7 + 0.08 * math.sin(i * 0.4 + t * 3), 0.6, 0.55 + 0.35 * ((i // 2) % 2))
    if s == 'stripe': return hsv(sk['h'], 0.8, 0.95) if (i // 2) % 3 else hsv(sk['h2'], 0.7, 0.4)
    if s == 'dots': return hsv(sk['h'], 0.55, 0.95) if i % 4 else (255, 255, 255)
    return hsv(sk['h'], 0.75, 0.95) if (i // 4) % 2 == 0 else hsv(sk['h2'], 0.75, 0.95)

class Snake:
    def __init__(s, x, y, length, sk, hero=False, speed=None):
        s.x, s.y, s.a = x, y, R.uniform(0, 2 * math.pi)
        s.len = length; s.sk = sk; s.hero = hero; s.alive = True
        s.sp = speed or (7.5 if hero else R.uniform(5.5, 7))
        s.trail = [(x - math.cos(s.a) * k, y - math.sin(s.a) * k) for k in range(0, 600, 3)]
        s.turn = 0; s.target = None; s.dead_t = None
    @property
    def r(s): return 13 + min(30, s.len / 45)
    def body(s, step=None):
        step = step or max(6, s.r * 0.55)
        pts, acc, out = s.trail, 0, [(s.x, s.y)]
        for i in range(1, len(pts)):
            d = math.dist(pts[i], pts[i - 1]); acc += d
            if acc >= step:
                out.append(pts[i]); acc = 0
            if len(out) * step > s.len: break
        return out
    def step(s, steer):
        s.a += max(-0.11, min(0.11, steer))
        s.x += math.cos(s.a) * s.sp; s.y += math.sin(s.a) * s.sp
        s.x = max(40, min(WORLD - 40, s.x)); s.y = max(40, min(WORLD - 40, s.y))
        if s.x in (40, WORLD - 40) or s.y in (40, WORLD - 40): s.a += 0.15
        s.trail.insert(0, (s.x, s.y))
        if len(s.trail) > 1200: s.trail.pop()

def ang_to(s, tx, ty):
    d = math.atan2(ty - s.y, tx - s.x) - s.a
    return (d + math.pi) % (2 * math.pi) - math.pi

# ---------- world ----------
pellets = [[R.uniform(0, WORLD), R.uniform(0, WORLD), R.uniform(5, 9), hsv(R.random(), 0.7, 1)] for _ in range(900)]
hero = Snake(WORLD / 2, WORLD / 2, 520, make_skin('hero'), hero=True)
enemies = []
for _ in range(9):
    a = R.uniform(0, 2 * math.pi); d = R.uniform(260, 900)
    enemies.append(Snake(WORLD / 2 + math.cos(a) * d, WORLD / 2 + math.sin(a) * d, R.uniform(300, 1500), make_skin('e')))
snakes = [hero] + enemies
events = []   # (t, kind)
score = int(hero.len)
cam = [hero.x, hero.y]; shake = 0.0
END_T = DUR - 4.2                 # twist starts
killer = None; over_t = None
title = R.choice(['WAIT FOR THE END', 'END DEKHNA MAT BHOOLNA', 'LAST 3 SECONDS...', 'IS SNAKE KA END DEKHO'])

def die(s, t):
    s.alive = False; s.dead_t = t
    for (bx, by) in s.body()[::2]:
        pellets.append([bx + R.uniform(-8, 8), by + R.uniform(-8, 8), R.uniform(9, 15), seg_color(s.sk, R.randint(0, 40), t)])
    events.append((t, 'impact'))

def hits_body(head, other, rad):
    hx, hy = head
    for (bx, by) in other.body()[3:]:
        if (hx - bx) ** 2 + (hy - by) ** 2 < (rad + other.r * 0.8) ** 2: return True
    return False

# ---------- fonts ----------
def F(sz): return ImageFont.truetype(FONT, sz * SS)
f_title, f_score, f_over = F(64), F(56), F(150)

frames_dir = '/tmp/snake_frames_%d' % SEED; os.makedirs(frames_dir, exist_ok=True)
bg_tile = None

def draw_bg(dr, ox, oy):
    dr.rectangle([0, 0, WW, WH], fill=(232, 234, 238))
    g = 90 * SS
    sx = -((ox * SS) % g); sy = -((oy * SS) % g)
    for i in range(int(WW / g) + 2):
        x = sx + i * g; dr.line([(x, 0), (x, WH)], fill=(220, 222, 228), width=2 * SS)
    for j in range(int(WH / g) + 2):
        y = sy + j * g; dr.line([(0, y), (WW, y)], fill=(220, 222, 228), width=2 * SS)

for fi in range(N):
    t = fi / FPS
    # --- AI ---
    for s in snakes:
        if not s.alive: continue
        if s.hero:
            if t < END_T:
                alive_e = [e for e in enemies if e.alive]
                if alive_e:
                    e = min(alive_e, key=lambda e: math.dist((e.x, e.y), (s.x, s.y)))
                    # cut in front of the enemy's head so it crashes into the hero's body
                    lead = 160 + e.r * 3
                    tx, ty = e.x + math.cos(e.a) * lead, e.y + math.sin(e.a) * lead
                    steer = ang_to(s, tx, ty) * 0.35
                else:
                    near = min(pellets, key=lambda p: (p[0] - s.x) ** 2 + (p[1] - s.y) ** 2)
                    steer = ang_to(s, near[0], near[1]) * 0.3
            else:
                if killer is None:
                    # a tiny snake appears right across the hero's path
                    px, py = s.x + math.cos(s.a) * 230, s.y + math.sin(s.a) * 230
                    killer = Snake(px - math.cos(s.a + math.pi / 2) * 160, py - math.sin(s.a + math.pi / 2) * 160, 180, make_skin('e'), speed=9)
                    killer.a = s.a + math.pi / 2; killer.trail = [(killer.x - math.cos(killer.a) * k, killer.y - math.sin(killer.a) * k) for k in range(0, 300, 3)]
                    snakes.append(killer); events.append((t, 'whoosh'))
                steer = 0.0
            s.step(steer)
        else:
            if s is killer:
                s.step(0.0); continue
            if s.target is None or R.random() < 0.02:
                s.target = R.choice(pellets)[:2]
            steer = ang_to(s, *s.target) * 0.25 + R.uniform(-0.05, 0.05)
            s.step(steer)
    # --- eat ---
    for s in snakes:
        if not s.alive: continue
        keep = []
        for p in pellets:
            if (p[0] - s.x) ** 2 + (p[1] - s.y) ** 2 < (s.r + p[2] + 6) ** 2:
                s.len += p[2] * 0.9
                if s.hero and R.random() < 0.08: events.append((t, 'pop'))
            else: keep.append(p)
        pellets[:] = keep
    while len(pellets) < 700:
        pellets.append([R.uniform(0, WORLD), R.uniform(0, WORLD), R.uniform(5, 9), hsv(R.random(), 0.7, 1)])
    # --- collisions ---
    for s in snakes:
        if not s.alive: continue
        for o in snakes:
            if o is s or not o.alive: continue
            if hits_body((s.x, s.y), o, s.r * 0.7):
                if s.hero and t < END_T: continue     # hero is invincible until the twist
                die(s, t)
                if o.hero: shake = 1.0
                if s.hero: over_t = t; shake = 1.6; events.append((t, 'glitch'))
                break
    if hero.alive: score = int(hero.len)
    # --- camera ---
    if hero.alive: cam[0] += (hero.x - cam[0]) * 0.18; cam[1] += (hero.y - cam[1]) * 0.18
    zoom = 1.0 / (1 + min(0.6, hero.len / 6000))
    shake *= 0.88
    ox = cam[0] - (W / 2) / zoom + R.uniform(-1, 1) * 18 * shake; oy = cam[1] - (H / 2) / zoom + R.uniform(-1, 1) * 18 * shake
    def P(x, y): return ((x - ox) * zoom * SS, (y - oy) * zoom * SS)
    # --- draw ---
    img = Image.new('RGB', (WW, WH)); dr = ImageDraw.Draw(img)
    draw_bg(dr, ox * zoom, oy * zoom)
    for (x, y, r, c) in pellets:
        X, Y = P(x, y)
        if -40 < X < WW + 40 and -40 < Y < WH + 40:
            rr = r * zoom * SS * (1 + 0.15 * math.sin(t * 6 + x)); dr.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=c)
    for s in sorted(snakes, key=lambda s: s.hero):
        if not s.alive: continue
        b = s.body(); rr = s.r * zoom * SS
        for i in range(len(b) - 1, -1, -1):
            X, Y = P(*b[i])
            if -80 < X < WW + 80 and -80 < Y < WH + 80:
                c = seg_color(s.sk, i, t)
                dr.ellipse([X - rr - 2 * SS, Y - rr - 2 * SS, X + rr + 2 * SS, Y + rr + 2 * SS], fill=tuple(int(v * 0.6) for v in c))
                dr.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=c)
        X, Y = P(s.x, s.y)
        for side in (-1, 1):
            ex = X + math.cos(s.a + side * 0.6) * rr * 0.55; ey = Y + math.sin(s.a + side * 0.6) * rr * 0.55
            er = rr * 0.38; dr.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(255, 255, 255))
            pr = er * 0.55; px = ex + math.cos(s.a) * er * 0.35; py = ey + math.sin(s.a) * er * 0.35
            dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(20, 20, 25))
    img = img.resize((W, H), Image.LANCZOS)
    if over_t is not None and t >= over_t:
        k = t - over_t
        img = img.filter(ImageFilter.GaussianBlur(min(6, k * 10)))
        ov = Image.new('RGBA', (W, H), (0, 0, 0, int(min(150, k * 300)))); img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    d2 = ImageDraw.Draw(img)
    # top banner
    d2.rectangle([0, 0, W, 150], fill=(17, 17, 20))
    fT = ImageFont.truetype(FONT, 62)
    tw = d2.textlength(title, font=fT); d2.text(((W - tw) / 2, 40), title, font=fT, fill=(255, 255, 255))
    # score
    fS = ImageFont.truetype(FONT, 58); st = f'{score:,}'
    sw = d2.textlength(st, font=fS); d2.text(((W - sw) / 2 + 3, H - 300 + 3), st, font=fS, fill=(0, 0, 0)); d2.text(((W - sw) / 2, H - 300), st, font=fS, fill=(255, 255, 255))
    if over_t is not None and t >= over_t:
        k = t - over_t; fO = ImageFont.truetype(FONT, 150); txt = 'GAME OVER'
        tw = d2.textlength(txt, font=fO); x0 = (W - tw) / 2; y0 = H / 2 - 120 + (1 - min(1, k * 4)) * -200
        for dx, col in ((-8, (255, 40, 90)), (8, (40, 220, 255))):
            d2.text((x0 + dx * (1 + math.sin(k * 40)), y0), txt, font=fO, fill=col)
        d2.text((x0, y0), txt, font=fO, fill=(255, 255, 255))
        fK = ImageFont.truetype(FONT, 54); kt = 'Itna bada... aur chhote se haar gaya 😅'.replace('😅', '')
        kw = d2.textlength(kt, font=fK); d2.text(((W - kw) / 2, y0 + 200), kt, font=fK, fill=(255, 230, 90))
    img.save(f'{frames_dir}/f{fi:05d}.jpg', quality=90)
    if fi % 60 == 0: print('frame', fi, '/', N, 'len', int(hero.len), 'alive', sum(e.alive for e in enemies), flush=True)

# ---------- audio ----------
SR = 44100
mix = np.zeros(int(SR * (DUR + 1)), np.float32)
def load(cat):
    d = os.path.join(SFX, cat); f = os.path.join(d, R.choice([x for x in os.listdir(d) if x.endswith('.mp3')]))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)
gain = {'pop': 0.25, 'impact': 0.7, 'whoosh': 0.6, 'glitch': 0.8}
last = {}
for (t, k) in events:
    if k == 'pop' and t - last.get(k, -9) < 0.25: continue
    last[k] = t; a = load(k) * gain[k]; i = int(t * SR); mix[i:i + len(a)] += a[:len(mix) - i]
# soft code-made beat (no copyrighted music)
bpm = 128; beat = 60 / bpm
for b in range(int(DUR / beat)):
    t0 = b * beat
    if over_t and t0 > over_t: break
    n = int(0.12 * SR); env = np.exp(-np.linspace(0, 8, n)); f0 = 55 if b % 2 == 0 else 82
    mix[int(t0 * SR):int(t0 * SR) + n] += 0.22 * np.sin(2 * np.pi * f0 * np.arange(n) / SR) * env
mix = np.clip(mix / max(1.0, np.abs(mix).max() * 1.1), -1, 1)
mix.astype(np.float32).tofile('/tmp/snake_audio.raw')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{frames_dir}/f%05d.jpg', '-f', 'f32le', '-ar', str(SR), '-ac', '1',
                '-i', '/tmp/snake_audio.raw', '-shortest', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', OUT], check=True)
print('done', OUT, 'events', len(events), 'final len', score)
