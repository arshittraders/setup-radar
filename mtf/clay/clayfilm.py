# Claymation film — same story beats/camera as the paper-cut film, rendered as plasticine on a clay set.
import os, sys, math, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pc'))
from clay import Sculpt, shade, E, POLY, TUBE, MANY, W, H
import clayset as CS_
from claypup import monkey, croc
from paper import place, composite
import film as PF      # story beats, camera path, helpers
from film import cam, croc_state, monkey_state, st, ease, to_screen, scaled, put, T_JUMP, T_LAND, BRANCH, CROC_P, WL, FPS, END, NF

BACK = FRONT = None
def init():
    global BACK, FRONT
    if BACK is None: BACK = CS_.build(); FRONT = CS_.build_front()

_C = {}
def pup(kind, pose, boil):
    key = (kind, boil, tuple(sorted((k, round(v, 2) if isinstance(v, float) else v) for k, v in pose.items())))
    if key not in _C:
        if len(_C) > 80: _C.clear()
        _C[key] = monkey(pose, boil) if kind == 'm' else croc(pose, boil)
    return _C[key]

def submerge(rgba, wl_local):
    """hide the croc below the waterline (local row), keep a faint translucent ghost."""
    h = rgba.shape[0]; yy = np.arange(h, dtype=np.float32)[:, None]
    k = np.clip((yy - wl_local) / 4, 0, 1)
    out = rgba.copy()
    out[..., :3] = out[..., :3] * (1 - 0.6 * k[..., None]) + np.array([40, 96, 120]) * 0.6 * k[..., None]
    out[..., 3] = out[..., 3] * (1 - 0.86 * k)
    return out

def foam(cx, cy, wdt, t):
    w_, h_ = 560, 60
    S = Sculpt(w_, h_); ts = st(t)
    S.add(TUBE([(30 + i * 500 / 14, 30 + 3 * math.sin(ts * 6 + i * 1.3)) for i in range(15)], 9), (226, 240, 242), 5, seed=800, lump=0.4)
    img = shade(S, fp=0)
    img = cv2.resize(img, (max(20, int(wdt) + 60), h_))
    return img, cx - img.shape[1] / 2, cy - 30

def clay_splash(t, cx, cy):
    u = (st(t) - T_LAND) / 0.75
    if not 0 <= u <= 1: return None
    w_, h_ = 520, 360; S = Sculpt(w_, h_); r = np.random.default_rng(3)
    for i in range(12):
        a = math.pi * (0.12 + 0.76 * r.random()); v = 150 + 170 * r.random()
        px = w_ / 2 + math.cos(a) * v * u * 0.9; py = h_ - 60 - math.sin(a) * v * u + 380 * u * u
        rad = (12 - 7 * u) * (0.7 + 0.6 * r.random())
        S.add(E(px, py, rad, rad * 1.15), (200, 232, 240), rad, seed=820 + i, lump=0.1, gloss=0.8)
    rr = 60 + 200 * u
    S.add(E(w_ / 2, h_ - 60, rr, rr * 0.15), (210, 236, 240), 6, seed=840, lump=0.2)
    S.carve(E(w_ / 2, h_ - 60, rr - 14, rr * 0.15 - 4), (60, 120, 140), depth=8)
    img = shade(S, fp=0)
    img[..., 3] *= (1 - 0.6 * u)
    return img, cx - w_ / 2, cy - h_ + 60

_PL = {}
def plaque():
    if 'p' not in _PL:
        w_, h_ = 600, 250
        S = Sculpt(w_, h_)
        S.add(lambda d, k: d.rounded_rectangle([20 * k, 20 * k, 580 * k, 220 * k], 60 * k, fill=255), (196, 110, 70), 30, seed=900, lump=1.0, flat=18)
        f = ImageFont.truetype(PF.FONT, 66 * 2); f2 = ImageFont.truetype(PF.FONTL, 34 * 2)
        S.add(lambda d, k: d.text((300 * k, 104 * k), 'क्ले एनिमेशन', font=ImageFont.truetype(PF.FONT, 66 * k), fill=255, anchor='mm'), (252, 236, 200), 5, z=18, seed=901, lump=0.2)
        S.add(lambda d, k: d.text((300 * k, 170 * k), 'KIWTECH STUDIO', font=ImageFont.truetype(PF.FONTL, 32 * k), fill=255, anchor='mm'), (252, 222, 150), 4, z=18, seed=902, lump=0.2)
        _PL['p'] = shade(S, fp=0.6)
    return _PL['p']

def frame(n):
    init()
    t = n / FPS; boil = int(t * 12) % 3
    camx, z = cam(t)
    out = None
    for l in BACK:
        im, sh = place(l.im, l.sh, l.p, camx, z, shadow=l.shadow)
        out = np.asarray(im, np.float32)[..., :3] if out is None else composite(out, im, sh)
    # water (screen space, under the zoom of the near-water plane)
    wt = CS_.water(camx, t)
    s_w = 1 + (z - 1) * 0.7
    y0 = int((CS_.WATER_TOP - H / 2) * s_w + H / 2)
    wt = cv2.resize(wt, (int(W * s_w), int(wt.shape[0] * s_w)))
    x0 = (wt.shape[1] - W) // 2; wt = wt[:, x0:x0 + W]
    hh = min(H - y0, wt.shape[0]); a = wt[:hh, :, 3:4] / 255
    out[y0:y0 + hh] = out[y0:y0 + hh] * (1 - a) + wt[:hh, :, :3] * a
    # birds
    for wx, wy, flap in PF.birds(t, camx, z):
        sx, sy, s = to_screen(wx, wy, 0.2, camx, z)
        S = Sculpt(50, 24); S.add(TUBE([(4, 12), (14, 4 if flap else 18), (25, 12), (36, 4 if flap else 18), (46, 12)], 5), (60, 40, 46), 3, lump=0.1)
        out = put(out, shade(S, fp=0), sx, sy, shadow=(2, 3), sha=0.2, shr=2)
    # croc
    cp, cwx, cwy, xsq = croc_state(t)
    crgba, (cax, cay) = pup('c', cp, boil)
    sx, sy, s = to_screen(cwx, cwy, CROC_P, camx, z)
    CSC = 1.1
    cr = scaled(crgba, s * CSC)
    if xsq < 0.98:
        hh_, ww_ = cr.shape[:2]; nw = max(8, int(ww_ * max(0.08, xsq)))
        cr = cv2.resize(cr, (nw, hh_)); ax = cax * s * CSC * nw / ww_
    else: ax = cax * s * CSC
    ay = cay * s * CSC
    cr = submerge(cr, ay + 6)
    out = put(out, cr, sx - ax, sy - ay, shadow=(6, 10), sha=0.35, shr=6)
    fm, fx, fy = foam(sx, sy + 6, cr.shape[1] * 0.8, t); out = put(out, fm, fx, fy, shadow=(2, 3), sha=0.2, shr=2)
    back_x = sx - 10 * s * CSC; back_y = sy - 44 * s * CSC
    mp, where, extra = monkey_state(t)
    mrgba, (max_, may_) = pup('m', mp, boil)
    MS = 0.8
    def draw_monkey(base, fx_, fy_, sc):
        m_ = scaled(mrgba, sc); return put(base, m_, fx_ - max_ * sc, fy_ - may_ * sc, shadow=(6, 9), sha=0.45, shr=5)
    if where == 'ride':
        out = draw_monkey(out, back_x, back_y + 2, MS * s)
    sp = clay_splash(t, back_x, sy) if where in ('air', 'ride') else None
    if sp is not None: rg, ox, oy = sp; out = put(out, rg, ox, oy, shadow=(3, 5), sha=0.3, shr=3)
    fl = FRONT[0]; im, sh = place(fl.im, fl.sh, fl.p, camx, z, shadow=fl.shadow); out = composite(out, im, sh)
    if where == 'branch':
        bx, by, bs = to_screen(BRANCH[0], BRANCH[1] + extra, 1.0, camx, z)
        out = draw_monkey(out, bx, by, MS * bs)
    if where == 'air':
        bx, by, bs = to_screen(BRANCH[0], BRANCH[1], 1.0, camx, z); u = extra
        out = draw_monkey(out, bx + (back_x - bx) * u, by + (back_y - by) * u - 210 * math.sin(math.pi * u), MS * (bs + (s - bs) * u))
    fl = FRONT[1]; im, sh = place(fl.im, fl.sh, fl.p, camx, z, shadow=fl.shadow); out = composite(out, im, sh)
    if t > 10.9:
        u = (st(t, 24) - 10.9) / 0.6
        drop = -330 + 330 * min(1, u) ** 0.6 + (16 * math.sin((t - 11.5) * 10) * math.exp(-(t - 11.5) * 3) if t > 11.5 else 0)
        out = put(out, plaque(), 60, 170 + drop, shadow=(10, 14), sha=0.45, shr=8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.3 * (((xx - W * 0.6) / (W * 0.85)) ** 2 + ((yy - H * 0.42) / (H * 0.8)) ** 2)
    out = out * vig[..., None] * np.array([1.03, 1.0, 0.95])
    if t < 0.4: out = out * (t / 0.4)
    if t > END - 0.35: out = out * max(0, (END - t) / 0.35)
    return np.clip(out, 0, 255).astype(np.uint8)

def sound():
    SR = PF.SR; n = int(END * SR); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32); rng = np.random.default_rng(5)
    def add(t0, s, g, pan=0.5):
        i = int(t0 * SR)
        if i < 0: s = s[-i:]; i = 0
        m = min(len(s), n - i); L[i:i + m] += s[:m] * g * (1 - pan) * 1.4; R[i:i + m] += s[:m] * g * pan * 1.4
    def sfx(rel, t_act, g, pan=0.5):
        s = PF.dec('/home/claude/setup-radar/' + rel); e = np.convolve(np.abs(s), np.ones(480) / 480, 'same'); pk = int(np.argmax(e))
        add(t_act - pk / SR, s / (np.abs(s).max() + 1e-9), g, pan)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def mallet(f, d=0.9):   # marimba-ish (woody, fits clay)
        m = int(d * SR); x = np.arange(m) / SR
        return (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * f * 4 * x) * np.exp(-x * 40)) * np.exp(-x * 5) * np.minimum(1, x / 0.002)
    def tuba(f, d):
        m = int(d * SR); x = np.arange(m) / SR; e = np.minimum(1, x / 0.03) * np.exp(-x * 2.5)
        return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x) + 0.2 * np.sin(6 * np.pi * f * x)) * e
    beat = 60 / 104
    bass = [50, 45, 47, 43]
    k = 0; t0 = 0.2
    while t0 < END - 1.0:
        bar = int(t0 / (4 * beat)) % 4
        if k % 2 == 0: add(t0, tuba(hz(bass[bar] - 12), beat * 0.8), 0.12)
        mel = [74, 78, 81, 78, 76, 74, 71, 74][k % 8] + (2 if bar == 2 else 0)
        if not (T_JUMP - 0.1 < t0 < T_LAND + 0.2): add(t0, mallet(hz(mel)), 0.08, 0.35 + 0.3 * (k % 2))
        t0 += beat / 2; k += 1
    # squishy clay foley: low thumps on every acting step of the monkey, boing jump, splash, plop
    for tt in np.arange(0.2, 2.6, 1 / 3): add(tt, (np.sin(2 * np.pi * 120 * np.arange(int(0.06 * SR)) / SR) * np.exp(-np.arange(int(0.06 * SR)) / SR * 50)).astype(np.float32), 0.05)
    sfx('sfx/boing/boing_04.mp3', T_JUMP + 0.08, 0.35)
    sfx('sfx/whoosh/whoosh_03.mp3', T_JUMP + 0.4, 0.22)
    i0 = int(T_LAND * SR); m = int(0.7 * SR); x = np.arange(m) / SR
    nz = np.convolve(rng.standard_normal(m), np.ones(18) / 18, 'same') * np.exp(-x * 6) * 1.2
    plop = np.sin(2 * np.pi * (500 - 380 * x / 0.15) * x) * np.exp(-x * 25) * (x < 0.15)
    add(T_LAND, (nz + 0.4 * plop).astype(np.float32), 0.45)
    for tt in np.arange(2.8, 4.6, 0.5): add(tt, (np.sin(2 * np.pi * 90 * np.arange(int(0.08 * SR)) / SR) * np.exp(-np.arange(int(0.08 * SR)) / SR * 40)).astype(np.float32), 0.12, 0.6)
    sfx('sfx/whoosh/whoosh_08.mp3', 6.5, 0.15, 0.6)
    sfx('sfx/boing/boing_05.mp3', 11.5, 0.22)
    sfx('sfx/pop/pop_06.mp3', 11.45, 0.18)
    for kk in range(6):
        t1 = 7.0 + kk * 0.7; mm = int(0.12 * SR); xx = np.arange(mm) / SR
        add(t1, (np.sin(2 * np.pi * (2600 + 900 * np.sin(xx * 60)) * xx) * np.exp(-xx * 30)).astype(np.float32), 0.04, 0.7)
    wind = PF.dec('/home/claude/setup-radar/sfx/ambience_wind/ambience_wind_01.mp3')[:n]; add(0, wind, 0.05)
    out = np.stack([L, R], 1)
    fi = int(0.3 * SR); out[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo = int(0.6 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out *= 0.71 / np.abs(out).max()
    return out

if __name__ == '__main__':
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/c_{ts}.png')
        sys.exit()
    outf = sys.argv[1] if len(sys.argv) > 1 else 'clay.mp4'
    a = sound()
    with wave.open(f'{HERE}/cmix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(PF.SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/cmix.wav',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', outf], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)):
            ff.stdin.write(fr.tobytes())
            if k % 48 == 0: print('frame', k, flush=True)
    ff.stdin.close(); ff.wait(); print('done', outf)
