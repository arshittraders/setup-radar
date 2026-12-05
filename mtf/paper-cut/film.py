# Paper-cut film: "Bandar aur Magarmach" — 13 s, 24 fps; character acting stepped at 12 fps (stop-motion).
import os, sys, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from paper import *
from scene import build, build_front, WATER_PLANES, water_strip, cw
from puppets import monkey, croc

FPS, SR = 24, 48000
END = 13.0; NF = int(END * FPS)
def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def st(t, f=12): return math.floor(t * f) / f

BACK = FRONT = None
def init():
    global BACK, FRONT
    if BACK is None: BACK = build(); FRONT = build_front()

# ---------------- camera ----------------
def cam(t):
    if t < 2.6: x = 150 * (1 - ease(t / 2.6)); z = 1.34 - 0.14 * ease(t / 2.6)
    elif t < 6.4: x = 0; z = 1.2 + 0.04 * ease((t - 2.6) / 3.8)
    else: x = 760 * ease((t - 6.4) / 5.0); z = 1.24 - 0.06 * ease((t - 6.4) / 5.0)
    return x, z

# ---------------- acting ----------------
T_JUMP, T_LAND = 4.9, 5.75
CROC_P = 0.74; WL = 905           # croc plane + waterline (strip 0.74 cuts it here)
BRANCH = (382, 600)               # monkey feet on the branch (tree plane p=1)
def croc_state(t):
    ts = st(t)
    if t < 2.6:
        u = ease(ts / 2.6); wx = 1060 - 520 * u; jaw = 0.1; look = 4; lid = 0.35
    elif t < T_JUMP:
        wx = 520; talk = (ts - 2.8) % 0.5 < 0.25 if 2.8 < ts < 4.6 else False
        jaw = 0.55 if talk else 0.1; look = -2; lid = 0.15
    else:
        cx_, _ = cam(t); wx = 520 - 200 * ease((t - T_LAND - 0.3) / 1.4) + cx_ * CROC_P * 1.06
        jaw = 0.05; look = 5; lid = 0.45 if t > T_LAND + 0.4 else 0.2
    bob = 4 * math.sin(ts * 3.1)
    turn = 0.0 if t < T_LAND + 0.3 else min(1.0, (ts - T_LAND - 0.3) / 0.33)
    return dict(tail=ts * 5.0, jaw=jaw, look=look, lid=lid, flip=turn < 0.5), wx, WL - 16 + bob, abs(math.cos(turn * math.pi))

def monkey_state(t):
    ts = st(t)
    if t < 2.6:   # munching jamun
        k = int(ts * 12) % 6
        return dict(arm_f=[-2.5, -2.7, -2.9, -2.7, -2.5, -2.3][k], mouth=0.5 if k in (2, 3) else 0.0, fruit=True, look=3), 'branch', 0
    if t < T_JUMP:   # notices the croc, gets excited
        k = int(ts * 12) % 4
        hop = [0, -8, -14, -6][k] if ts > 3.6 else 0
        return dict(arm_f=-2.6 if ts > 3.6 else -0.4, arm_b=2.4 if ts > 3.6 else 0.3, mouth=0.6 if ts > 3.6 else 0.2, look=4, head=0.15), 'branch', hop
    if t < T_LAND:   # the leap
        u = (ts - T_JUMP) / (T_LAND - T_JUMP)
        return dict(arm_f=-2.9, arm_b=2.9, leg_f=0.9, leg_b=-0.7, mouth=0.9, squash=0.92, head=-0.2 + 0.4 * u, look=4), 'air', u
    k = int(ts * 12) % 4
    sq = 1 - 0.14 * math.exp(-(t - T_LAND) * 9)
    return dict(arm_f=[-2.8, -2.4, -2.8, -2.4][k] if t > T_LAND + 0.5 else -1.0, arm_b=2.6 if t > T_LAND + 0.5 else 1.0, mouth=0.7, squash=sq, look=4, tail=ts * 3), 'ride', 0

_CACHE = {}
def puppet(kind, pose):
    key = (kind, tuple(sorted((k, round(v, 2) if isinstance(v, float) else v) for k, v in pose.items())))
    if key not in _CACHE:
        if len(_CACHE) > 60: _CACHE.clear()
        _CACHE[key] = monkey(pose) if kind == 'm' else croc(pose)
    return _CACHE[key]

def put(base, rgba, x, y, shadow=(5, 7), sha=0.42, shr=4):
    """paste puppet RGBA with its own cast shadow onto base at top-left (x,y), clipped."""
    h, w = rgba.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return base
    a = rgba[..., 3] / 255
    s = shift(gblur(a, shr), *shadow) * sha
    sub = base[y0:y1, x0:x1]
    sa = s[y0 - y:y1 - y, x0 - x:x1 - x]; aa = a[y0 - y:y1 - y, x0 - x:x1 - x][..., None]
    sub = sub * (1 - sa[..., None])
    sub = sub * (1 - aa) + rgba[y0 - y:y1 - y, x0 - x:x1 - x, :3] * aa
    base[y0:y1, x0:x1] = sub
    return base

def to_screen(wx, wy, p, camx, z):
    s = 1 + (z - 1) * min(1.0, p); sx = (wx - camx * p - W / 2) * s + W / 2; sy = (wy - H / 2) * s + H / 2
    return sx, sy, s

def scaled(rgba, s):
    if abs(s - 1) < 0.01: return rgba
    h, w = rgba.shape[:2]
    return np.asarray(Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').resize((int(w * s), int(h * s)), Image.BILINEAR), np.float32)

def splash_pieces(t, cx, cy):
    """paper droplets + ripple rings after the landing (stepped 12 fps)."""
    u = (st(t) - T_LAND) / 0.75
    if not 0 <= u <= 1: return None
    w, h = 520, 360; ox, oy = cx - w / 2, cy - h + 60
    r = np.random.default_rng(3)
    def dd(d, k):
        for i in range(14):
            a = math.pi * (0.12 + 0.76 * r.random()); v = 150 + 170 * r.random()
            px = w / 2 + math.cos(a) * v * u * 0.9; py = h - 60 - math.sin(a) * v * u + 380 * u * u
            sz = (13 - 8 * u) * (0.7 + 0.6 * r.random())
            P(d, [(px, py - sz * 1.6), (px + sz, py), (px, py + sz), (px - sz, py)], k)
    m1 = mask_from(dd, w, h)
    def dr(d, k):
        rr = 60 + 200 * u
        P(d, ell(w / 2, h - 60, rr, rr * 0.16, 60), k)
    ring = mask_from(dr, w, h); inner = mask_from(lambda d, k: P(d, ell(w / 2, h - 60, 50 + 200 * u, (50 + 200 * u) * 0.12, 60), k), w, h)
    ring = np.clip(ring - inner, 0, 1)
    out = stack([paper(ring, (200, 232, 236), 501), paper(m1, (226, 244, 248), 502)], w, h)
    out[..., 3] *= (1 - 0.6 * u)
    return out, ox, oy

def birds(t, camx, z):
    if not 6.6 < t < 12.8: return []
    out = []
    for i in range(3):
        wx = 980 - (t - 6.6) * 70 + i * 60 + camx * 0.2; wy = 300 + i * 26 + 6 * math.sin(t * 2 + i)
        flap = int(st(t, 8) * 8 + i) % 2
        out.append((wx, wy, flap))
    return out

FONT = '/home/claude/setup-radar/toon/fonts/baloo-2-devanagari-800-normal.woff2'
FONTL = '/home/claude/setup-radar/toon/fonts/baloo-2-latin-800-normal.woff2'
_BANNER = {}
def banner():
    if 'b' not in _BANNER:
        w, h = 600, 260
        def db(d, k):
            P(d, deckle([(20, 20), (580, 20), (580, 200), (300, 240), (20, 200)], 1.2, 9), k)
        base = paper(mask_from(db, w, h), (246, 234, 210), 601)
        def dbor(d, k):
            P(d, deckle([(36, 36), (564, 36), (564, 188), (300, 224), (36, 188)], 1.0, 10), k)
        inner = paper(mask_from(dbor, w, h), (196, 60, 50), 602)
        def dtx(d, k):
            f = ImageFont.truetype(FONT, 64 * k); f2 = ImageFont.truetype(FONTL, 34 * k)
            d.text((300 * k, 100 * k), 'पेपर कट एनिमेशन', font=f, fill=255, anchor='mm')
            d.text((300 * k, 168 * k), 'KIWTECH STUDIO', font=f2, fill=255, anchor='mm')
        txt = paper(mask_from(dtx, w, h), (252, 240, 214), 603, edge=0.8)
        _BANNER['b'] = stack([base, inner, txt], w, h, sh=(3, 4), shr=2, sha=0.5)
    return _BANNER['b']

def frame(n):
    init()
    t = n / FPS
    camx, z = cam(t)
    out = None
    for l in BACK:
        im, sh = place(l.im, l.sh, l.p, camx, z, shadow=l.shadow)
        out = np.asarray(im, np.float32)[..., :3] if out is None else composite(out, im, sh)
    # birds (far plane)
    bpc = birds(t, camx, z)
    for wx, wy, flap in bpc:
        sx, sy, s = to_screen(wx, wy, 0.2, camx, z)
        m = mask_from(lambda d, k: P(d, [(0, 10), (14, 0 if flap else 14), (22, 10), (30, 0 if flap else 14), (44, 10), (22, 16)], k), 46, 20)
        out = put(out, paper(m, (60, 40, 50), 700), sx, sy, shadow=(2, 3), sha=0.25, shr=2)
    # croc (+ rider + splash) between far water and the 0.74 strip
    cp, cwx, cwy, xsq = croc_state(t)
    crgba, (cax, cay) = puppet('c', cp)
    sx, sy, s = to_screen(cwx, cwy, CROC_P, camx, z)
    CS = 1.1
    cr = scaled(crgba, s * CS)
    if xsq < 0.98:   # paper puppet turning round: squash horizontally about its anchor
        hh, ww = cr.shape[:2]; nw = max(8, int(ww * max(0.08, xsq)))
        cr2 = np.asarray(Image.fromarray(np.clip(cr, 0, 255).astype(np.uint8), 'RGBA').resize((nw, hh), Image.BILINEAR), np.float32)
        out = put(out, cr2, sx - cax * s * CS * nw / ww, sy - cay * s * CS, shadow=(6, 10), sha=0.4, shr=5)
    else:
        out = put(out, cr, sx - cax * s * CS, sy - cay * s * CS, shadow=(6, 10), sha=0.4, shr=5)
    back_x = sx - 10 * s * CS; back_y = sy - 44 * s * CS
    mp, where, extra = monkey_state(t)
    mrgba, (max_, may_) = puppet('m', mp)
    MS = 0.8
    def draw_monkey(base, fx, fy, sc):
        m_ = scaled(mrgba, sc)
        return put(base, m_, fx - max_ * sc, fy - may_ * sc, shadow=(5, 8), sha=0.42, shr=4)
    if where in ('air', 'ride'):
        if where == 'air':
            pass
        else:
            out = draw_monkey(out, back_x, back_y + 2, MS * s)
        sp = splash_pieces(t, back_x, sy)
        if sp is not None:
            rg, ox, oy = sp; out = put(out, rg, ox, oy, shadow=(3, 5), sha=0.3, shr=3)
    # water strips + near bank / tree
    for p, y, c, sd in WATER_PLANES:
        if p == 1.0:
            fl = FRONT[0]; im, sh = place(fl.im, fl.sh, fl.p, camx, z, shadow=fl.shadow); out = composite(out, im, sh)
            if where == 'branch':
                bx, by, bs = to_screen(BRANCH[0], BRANCH[1] + extra, 1.0, camx, z)
                out = draw_monkey(out, bx, by, MS * bs)
        rg = water_strip(p, y, c, sd, st(t))
        lay = Layer(rg, p, shadow=(6, 10), shr=6, sha=0.35)
        im, sh = place(lay.im, lay.sh, p, camx, z, shadow=lay.shadow); out = composite(out, im, sh)
    if where == 'air':
        bx, by, bs = to_screen(BRANCH[0], BRANCH[1], 1.0, camx, z)
        u = extra
        fx = bx + (back_x - bx) * u; fy = by + (back_y - by) * u - 210 * math.sin(math.pi * u)
        out = draw_monkey(out, fx, fy, MS * (bs + (s - bs) * u))
    fl = FRONT[1]; im, sh = place(fl.im, fl.sh, fl.p, camx, z, shadow=fl.shadow); out = composite(out, im, sh)
    # end banner on strings
    if t > 10.9:
        u = (st(t, 24) - 10.9) / 0.7
        drop = -330 + 330 * (1 - math.cos(min(u, 1) * math.pi / 2)) + (14 * math.sin((t - 11.6) * 9) * math.exp(-(t - 11.6) * 2.5) if t > 11.6 else 0)
        b = banner(); bx, by = 60, 170 + drop
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for xs in (150, 570): d.line([(xs, 0), (xs, by + 24)], fill=(70, 50, 40), width=2)
        out = put(np.asarray(im, np.float32), b, bx, by, shadow=(8, 12), sha=0.45, shr=6)
    # light grade: warm key, vignette, tiny grain
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.32 * (((xx - W * 0.6) / (W * 0.85)) ** 2 + ((yy - H * 0.42) / (H * 0.8)) ** 2)
    out = out * vig[..., None] * np.array([1.03, 1.0, 0.96])
    if t < 0.4: out = out * (t / 0.4)
    if t > END - 0.35: out = out * max(0, (END - t) / 0.35)
    return np.clip(out, 0, 255).astype(np.uint8)

# ---------------- sound ----------------
def dec(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.float32).copy()
def sound():
    n = int(END * SR); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32); rng = np.random.default_rng(2)
    def add(t0, s, g, pan=0.5):
        i = int(t0 * SR)
        if i < 0: s = s[-i:]; i = 0
        m = min(len(s), n - i); L[i:i + m] += s[:m] * g * (1 - pan) * 1.4; R[i:i + m] += s[:m] * g * pan * 1.4
    def place_sfx(rel, t_act, g, pan=0.5):
        s = dec('/home/claude/setup-radar/' + rel); e = np.convolve(np.abs(s), np.ones(480) / 480, 'same'); pk = int(np.argmax(e))
        add(t_act - pk / SR, s / (np.abs(s).max() + 1e-9), g, pan)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def kalimba(f, d=1.4):
        m = int(d * SR); x = np.arange(m) / SR
        return (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(2 * np.pi * f * 5.4 * x) * np.exp(-x * 30)) * np.exp(-x * 3.2) * np.minimum(1, x / 0.002)
    def pad(fs, d):
        m = int(d * SR); x = np.arange(m) / SR; env = np.minimum(1, x / 0.8) * np.minimum(1, (d - x) / 0.8)
        return sum(np.sin(2 * np.pi * f * x + 0.3 * np.sin(2 * np.pi * 0.2 * x)) for f in fs) * env / len(fs)
    # warm pad bed + kalimba melody (D major pentatonic), 84 bpm
    beat = 60 / 84
    chords = [[62, 66, 69], [59, 62, 66], [55, 59, 62], [57, 61, 64]]
    for i, ch in enumerate(chords * 2):
        t0 = i * 4 * beat * 0.5 * 2
        if t0 > END: break
        add(t0, pad([hz(m - 12) for m in ch], 4 * beat * 1.1), 0.05)
    mel = [74, 76, 78, 81, 78, 76, 74, 71, 74, 76, 81, 83, 81, 78, 76, 74, 78, 81, 83, 86, 83, 81, 78, 76]
    for k, m in enumerate(mel):
        t0 = 0.3 + k * beat / 2 * 1.0
        if t0 > END - 1: break
        if T_JUMP - 0.1 < t0 < T_LAND + 0.2: continue
        add(t0, kalimba(hz(m)), 0.10, 0.3 + 0.4 * (k % 2))
    # SFX: paper rustle on camera moves + jump, splash, birds, wind bed
    place_sfx('sfx/paper/paper_02.mp3', 0.5, 0.25, 0.4)
    place_sfx('sfx/paper/paper_04.mp3', T_JUMP + 0.05, 0.35, 0.45)
    place_sfx('sfx/whoosh/whoosh_06.mp3', T_JUMP + 0.4, 0.25, 0.5)
    place_sfx('sfx/paper/paper_01.mp3', 6.6, 0.2, 0.6)
    place_sfx('sfx/paper/paper_03.mp3', 11.1, 0.28, 0.5)
    place_sfx('sfx/pop/pop_06.mp3', 11.6, 0.2, 0.5)
    # splash: filtered noise burst + plop
    i0 = int(T_LAND * SR); m = int(0.7 * SR); x = np.arange(m) / SR
    nz = np.convolve(rng.standard_normal(m), np.ones(18) / 18, 'same') * np.exp(-x * 6) * 1.2
    plop = np.sin(2 * np.pi * (500 - 380 * x / 0.15) * x) * np.exp(-x * 25) * (x < 0.15)
    add(T_LAND, (nz + 0.4 * plop).astype(np.float32), 0.45)
    # croc 'talk' clicks (paper jaw)
    for tt in np.arange(2.8, 4.6, 0.5): place_sfx('sfx/click/click_05.mp3', tt, 0.08, 0.6)
    # birds
    for k in range(6):
        t0 = 7.0 + k * 0.7; m = int(0.12 * SR); x = np.arange(m) / SR
        add(t0, (np.sin(2 * np.pi * (2600 + 900 * np.sin(x * 60)) * x) * np.exp(-x * 30)).astype(np.float32), 0.04, 0.7)
    wind = dec('/home/claude/setup-radar/sfx/ambience_wind/ambience_wind_01.mp3')[:n]
    add(0, wind, 0.06)
    out = np.stack([L, R], 1)
    fi = int(0.3 * SR); out[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo = int(0.6 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out *= 0.71 / np.abs(out).max()
    return out

if __name__ == '__main__':
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/p_{ts}.png')
        sys.exit()
    outf = sys.argv[1] if len(sys.argv) > 1 else 'paper-cut.mp4'
    a = sound()
    with wave.open(f'{HERE}/pmix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/pmix.wav',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', outf], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)):
            ff.stdin.write(fr.tobytes())
            if k % 48 == 0: print('frame', k, flush=True)
    ff.stdin.close(); ff.wait(); print('done', outf)
