# Tiklu Tashan — "Dadi ka gym". usage: python3 tkrender.py out.mp4 | ONLY=1,2 python3 tkrender.py
import sys, os, math, subprocess, wave, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from draw import W, H, S, OUT, ease, _e, _l, _p, _a
from tk import room, cylinder, tiklu, dadi, lift_hands, F, FL
SR, FPS = 48000, 30
SFXD = '/home/claude/setup-radar'
OUTF = sys.argv[1] if len(sys.argv) > 1 else 'tiklu-dadi.mp4'

STARTS = [0.4, 4.8, 8.1, 13.55, 17.15]
TEMPO = [1.0, 1.0, 1.0, 1.0, 1.0]
TEXT = ["दादी देखो छह महीने का जिम ये रहे मेरे डोले", "अच्छा तो ज़रा ये सिलेंडर छत पर पहुँचा दे",
        "बस दादी एक सेकंड ये सिलेंडर है या हाथी", "हट और जिम की फ़ीस मेरी पेंशन से जाती है ना", "भाई असली जिम तो दादी है"]
KEY = [{"जिम", "डोले"}, {"सिलेंडर", "छत"}, {"हाथी"}, {"फ़ीस", "पेंशन"}, {"असली", "दादी"}]
def dec(path, tempo=1.0):
    af = ['-af', f'atempo={tempo}'] if tempo != 1.0 else []
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, *af, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
VO = [dec(f'{HERE}/tkvo/tn-l{i+1}.mp3', TEMPO[i]) for i in range(5)]
DUR = [len(v) / SR for v in VO]
END = round(STARTS[4] + DUR[4] + 1.4, 2); NF = int(END * FPS)

def word_times(i):
    v = VO[i]; hop = int(SR * 0.02)
    rms = np.array([np.sqrt(np.mean(v[j:j + hop] ** 2)) for j in range(0, len(v) - hop, hop)])
    voiced = rms > rms.max() * 0.08
    words = TEXT[i].split(); wts = np.array([len(w) + 2 for w in words], float)
    cum = np.cumsum(voiced.astype(float)); tot = cum[-1]
    b = np.concatenate([[0], np.cumsum(wts) / wts.sum()]) * tot
    out = []
    for k, w in enumerate(words):
        a = np.searchsorted(cum, b[k] + 0.5) * 0.02; e = max(np.searchsorted(cum, b[k + 1]) * 0.02, a + 0.12)
        out.append((STARTS[i] + a, STARTS[i] + e, w))
    return out
WORDS = [word_times(i) for i in range(5)]
def wt(i, w):
    for a, b, x in WORDS[i]:
        if x == w: return a
    raise KeyError(w)
def talk(i, t):
    if not (STARTS[i] <= t <= STARTS[i] + DUR[i]): return 0.0
    j = int((t - STARTS[i]) * SR); v = VO[i][max(0, j - 800): j + 800]
    return float(min(1, np.sqrt(np.mean(v ** 2)) * 9)) if len(v) else 0.0

# key story beats, tied to the words
T_FLEX = wt(0, 'देखो') - 0.05          # Tiklu snaps into the flex
T_POP = wt(0, 'डोले')                  # tiny muscle pops
T_POINT = wt(1, 'सिलेंडर') - 0.1       # Dadi points the stick at the cylinder
T_CUT_LIFT = STARTS[2] - 0.15
T_FALL = wt(2, 'हाथी') + 0.45           # Tiklu gives up, falls on his bum
T_LIFT = STARTS[3] + 0.05              # Dadi: 'हट!' — lifts it one-handed
T_WALK = T_LIFT + 0.7
T_CU = STARTS[4] - 0.25                # close-up to camera
T_RIM = STARTS[4] + DUR[4] + 0.12

ROOM = room()
def layer(): im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def comp(b, im):
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32); al = a[..., 3:4] / 255; return b * (1 - al) + a[..., :3] * al
def zoom(fr, z, cx, cy, dx=0, dy=0):
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); w, h = W / z, H / z
    x0 = min(max(cx - w / 2 + dx, 0), W - w); y0 = min(max(cy - h / 2 + dy, 0), H - h)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)
def burst(d, x, y, t0, t, r=60, col=(255, 220, 60, 255)):
    u = (t - t0) / 0.35
    if not 0 <= u <= 1: return
    for k in range(8):
        a = k / 8 * 6.28; r0 = r * (0.3 + u); r1 = r * (0.6 + u)
        c = col[:3] + (int(255 * (1 - u)),)
        _l(d, [(x + math.cos(a) * r0, y + math.sin(a) * r0), (x + math.cos(a) * r1, y + math.sin(a) * r1)], fill=c, width=int(7 * S))
def speedlines(d, x, y, t0, t, up=True):
    u = (t - t0) / 0.3
    if not 0 <= u <= 1: return
    for k in range(5):
        xx = x - 60 + k * 30
        _l(d, [(xx, y + 40 - 120 * u), (xx, y + 120 - 120 * u)], fill=(255, 255, 255, int(220 * (1 - u))), width=int(6 * S))

TX, DX, CYLX = 250, 530, 625
def shot_flex(t):
    fr = ROOM.copy(); L, d = layer()
    cylinder(d, CYLX, 1240, k=0.8)
    dadi(d, DX, 1245, mood='flat', pose='stand', k=0.9, flip=True, talk=0)
    pose = 'flex' if t >= T_FLEX else 'stand'
    pump = 0.0 if t < T_POP else min(1, (t - T_POP) / 0.15)
    jump = -30 * math.sin(min(1, max(0, (t - T_FLEX) / 0.25)) * math.pi) if t >= T_FLEX else 0
    tiklu(d, TX, 1238 + jump, mood='smug', pose=pose, k=0.9, talk=talk(0, t), red=0.25 * pump, t=t)
    burst(d, TX - 135, 1238 - 0.9 * 290 - 10, T_POP, t, r=50); burst(d, TX + 135, 1238 - 0.9 * 290 - 10, T_POP + 0.05, t, r=50)
    fr = comp(fr, L)
    z = 1.18 + 0.04 * t / 4.6
    return zoom(fr, z, 380, 900)

def shot_dadi(t):
    fr = ROOM.copy(); L, d = layer()
    cylinder(d, CYLX, 1240, k=0.8)
    pose = 'point' if t >= T_POINT else 'stand'
    dadi(d, DX, 1245, mood='flat', pose=pose, k=0.9, flip=True, talk=talk(1, t))
    tiklu(d, TX, 1238, mood='smug', pose='flex', k=0.9, t=t)
    fr = comp(fr, L)
    # slow push from Dadi's face toward the cylinder on the point
    u = ease((t - T_POINT) / 0.5) if t >= T_POINT else 0
    return zoom(fr, 1.75, 545 + 60 * u, 930 + 60 * u)

def shot_lift(t):
    fr = ROOM.copy(); L, d = layer()
    effort = min(1, (t - STARTS[2]) / 3.5)
    dadi(d, DX + 40, 1245, mood='flat', pose='hip', k=0.9, flip=True, talk=0)
    if t < T_FALL:
        sh = 4 * math.sin(t * 55) * (0.4 + effort)
        tiklu(d, 330 + sh, 1238, mood='strain', pose='lift', k=0.9, red=0.15 + 0.7 * effort, t=t)
        wob = 0.03 * math.sin(t * 40) * effort
        top = cylinder(d, 330, 1250, k=0.75, ang=wob)
        lift_hands(d, 330 + sh, top[1] + 12, k=0.9)
    else:
        u = min(1, (t - T_FALL) / 0.2)
        tiklu(d, 300, 1238, mood='shock', pose='sitshock', k=0.9, sit=True, t=t)
        cylinder(d, 420, 1250, k=0.75)
        burst(d, 300, 1200, T_FALL + 0.12, t, r=70, col=(255, 255, 255, 255))
    fr = comp(fr, L)
    cam = 3 * math.sin(t * 47) * effort if t < T_FALL else 10 * math.sin(t * 80) * max(0, 1 - (t - T_FALL - 0.12) / 0.3) * (t > T_FALL + 0.12)
    z = 1.45 + 0.15 * effort if t < T_FALL else 1.45
    return zoom(fr, z, 380, 930, dx=cam, dy=cam * 0.5)

def shot_dadi_lift(t):
    fr = ROOM.copy(); L, d = layer()
    tiklu(d, 220, 1238, mood='shock', pose='sitshock', k=0.9, sit=True, t=t)
    walk = ease((t - T_WALK) / 2.2) if t >= T_WALK else 0
    dx = 470 + 95 * walk; dy = 1245 - 90 * max(0, walk - 0.55) / 0.45 * (walk > 0.55)
    bob = 6 * abs(math.sin(t * 7)) * (t > T_WALK)
    if t < T_LIFT:
        dadi(d, dx, dy, mood='flat', pose='stand', k=0.9, talk=talk(3, t))
        cylinder(d, dx + 120, dy - 5, k=0.75)
    else:
        lift = ease((t - T_LIFT) / 0.25)
        hand = dadi(d, dx, dy - bob, mood='smug' if talk(3, t) < 0.15 else 'flat', pose='carry', k=0.9, talk=talk(3, t))
        cy0 = dy - 5; cy1 = hand[1] + 20
        cylinder(d, hand[0] + (1 - lift) * 20, cy0 + (cy1 - cy0) * lift, k=0.75)
        speedlines(d, hand[0], hand[1], T_LIFT, t)
        burst(d, hand[0], hand[1] - 180, T_LIFT + 0.2, t, r=80)
    fr = comp(fr, L)
    return zoom(fr, 1.22, 400 + 90 * walk, 900 - 40 * walk)

def shot_cu(t):
    fr = ROOM.copy(); L, d = layer()
    tiklu(d, 360, 1238, mood='sheep', pose='sheep', k=1.0, talk=talk(4, t), t=t)
    fr = comp(fr, L)
    z = 2.05 + 0.1 * ease((t - T_CU) / 2.5)
    return zoom(fr, z, 360, 760)

def caption(fr, t):
    cur = None
    for i, ws in enumerate(WORDS):
        if ws[0][0] - 0.05 <= t <= ws[-1][1] + 0.35:
            idx = max([k for k, w in enumerate(ws) if w[0] <= t] or [0]); cur = (i, ws, idx)
    if not cur: return fr
    i, ws, idx = cur; start = (idx // 3) * 3; chunk = ws[start:start + 3]
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    f0 = F(76); widths = [d.textlength(w[2] + ' ', font=f0) for w in chunk]
    x = (W - sum(widths)) / 2; y = 1120
    for (a, b, w), wd in zip(chunk, widths):
        if a > t: x += wd; continue
        pop = 1 + 0.18 * max(0, 1 - (t - a) / 0.12); f = f0 if pop < 1.02 else F(int(76 * pop))
        d.text((x, y - (f.size - 76) / 2), w, font=f, fill=(255, 214, 40) if w in KEY[i] else (255, 255, 255), stroke_width=9, stroke_fill=(20, 14, 10))
        x += wd
    return np.asarray(im, np.float32)

VIG = None
def frame(n):
    t = n / FPS
    if t < STARTS[1] - 0.15: fr = shot_flex(t)
    elif t < T_CUT_LIFT: fr = shot_dadi(t)
    elif t < STARTS[3] - 0.15: fr = shot_lift(t)
    elif t < T_CU: fr = shot_dadi_lift(t)
    else: fr = shot_cu(t)
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W]
        VIG = (1 - 0.22 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2))[..., None]
    fr = caption(fr * VIG, t)
    if t > END - 0.3: fr = fr * max(0, (END - t) / 0.3)
    return np.clip(fr, 0, 255).astype(np.uint8)

# ---------------- sound: library SFX placed so each one's PEAK lands on its action ----------------
SFX_LOG = []
def sound():
    n = int(END * SR); out = np.zeros((n, 2), np.float32); rng = np.random.default_rng(4)
    def place(rel, t_action, gain, pan=0.5, name=''):
        s = dec(f'{SFXD}/{rel}')
        env = np.convolve(np.abs(s), np.ones(480) / 480, 'same'); pk = int(np.argmax(env))
        i0 = int(t_action * SR) - pk
        if i0 < 0: s = s[-i0:]; i0 = 0
        m = min(len(s), n - i0); s = s[:m] / (np.abs(s).max() + 1e-9) * gain
        out[i0:i0 + m, 0] += s * (1 - pan) * 2 ** 0.5 * 0.7; out[i0:i0 + m, 1] += s * pan * 2 ** 0.5 * 0.7
        SFX_LOG.append((name or rel, round(t_action, 2), round(pk / SR, 2)))
    # music: bouncy ukulele bed; tension roll during the lift; back to bouncy for the payoff
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def tone(t0, d, f, g, dc=6, pan=0.5):
        i = int(t0 * SR); m = min(int(d * SR), n - i); x = np.arange(m) / SR
        s = np.sin(2 * np.pi * f * x) * g * np.exp(-x * dc); out[i:i + m, 0] += s * (1 - pan); out[i:i + m, 1] += s * pan
    bt = 60 / 124 / 2; prog = [[62, 66, 69], [67, 71, 74], [69, 73, 76], [62, 66, 69]]
    k = 0
    while k * bt < END - 0.4:
        t0 = k * bt
        if STARTS[2] - 0.1 <= t0 < T_FALL:      # tension: low pulsing toms that speed up
            if k % 2 == 0 or t0 > T_FALL - 1.5: tone(t0, 0.25, 90 + 40 * (t0 - STARTS[2]) / 4, 0.22, 14)
        elif t0 < T_FALL + 0.4 or t0 > T_LIFT:
            ch = prog[(k // 8) % 4]; f = hz(ch[[0, 1, 2, 1][k % 4]] + 12)
            tone(t0, 0.3, f, 0.07, 11, 0.5 + 0.3 * math.sin(k)); tone(t0, 0.3, f * 2, 0.02, 16)
            if k % 4 == 0: tone(t0, 0.4, hz(ch[0] - 24), 0.14, 6)
        k += 1
    # --- SFX, each a different sample, peak on the beat ---
    place('sfx/whoosh/whoosh_03.mp3', T_FLEX + 0.08, 0.45, 0.4, 'flex swipe')
    place('sfx/boing/boing_04.mp3', T_POP + 0.02, 0.38, 0.5, 'muscle boing')
    place('sfx/pop/pop_06.mp3', T_POP + 0.06, 0.3, 0.6, 'muscle pop')
    place('sfx/whoosh/whoosh_02.mp3', STARTS[1] - 0.15, 0.32, 0.6, 'cut to dadi')
    place('sfx/whoosh/whoosh_06.mp3', T_POINT + 0.1, 0.45, 0.65, 'stick point')
    place('sfx/whoosh/whoosh_10.mp3', T_CUT_LIFT, 0.32, 0.4, 'cut to lift')
    place('sfx/riser/riser_04.mp3', T_FALL - 0.1, 0.22, 0.5, 'strain riser')
    place('sfx/whoosh/whoosh_07.mp3', T_FALL + 0.05, 0.45, 0.45, 'fall swoosh')
    place('sfx/boing/boing_01.mp3', T_FALL + 0.14, 0.42, 0.45, 'bum boing')
    place('sfx/drum/drum_04.mp3', T_FALL + 0.12, 0.5, 0.5, 'bum thud')
    place('sfx/whoosh/whoosh_09.mp3', T_LIFT + 0.18, 0.5, 0.6, 'dadi lift')
    place('sfx/magic/magic_05.mp3', T_LIFT + 0.25, 0.3, 0.65, 'lift sparkle')
    place('sfx/whoosh/whoosh_08.mp3', T_CU, 0.3, 0.5, 'cut to close-up')
    place('sfx/drum/drum_01.mp3', T_RIM, 0.55, 0.5, 'rimshot')
    # footsteps for Dadi's walk
    for j in range(5): tone(T_WALK + j * 0.45, 0.08, 140, 0.12, 40, 0.6)
    # strain grunt-shake rattle on the cylinder
    for tt in np.arange(STARTS[2] + 0.5, T_FALL, 0.11): tone(tt, 0.04, 1200 + 400 * rng.random(), 0.03, 80, 0.45)
    vo = np.zeros(n, np.float32)
    for i, v in enumerate(VO):
        a = int(STARTS[i] * SR); m = min(len(v), n - a); vo[a:a + m] += v[:m]
    env = np.convolve((np.abs(vo) > 0.02).astype(np.float32), np.ones(4800) / 4800, 'same')
    out *= (1 - 0.45 * np.clip(env * 3, 0, 1))[:, None]
    out += vo[:, None]
    # audience laugh after the rimshot
    lg = dec('/home/claude/setup-radar/toon/assets/laugh.mp3'); a = int((T_RIM + 0.25) * SR); m = min(len(lg), n - a)
    out[a:a + m] += (lg[:m] * 0.35 * np.linspace(1, 0.2, m))[:, None]
    fo = int(0.3 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out *= min(1.0, 0.71 / np.abs(out).max())
    return out

if __name__ == '__main__':
    print('beats', {k: round(v, 2) for k, v in dict(T_FLEX=T_FLEX, T_POP=T_POP, T_POINT=T_POINT, T_FALL=T_FALL, T_LIFT=T_LIFT, T_CU=T_CU, T_RIM=T_RIM, END=END).items()})
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/k_{ts}.png')
        sys.exit()
    a = sound(); print('sfx', SFX_LOG)
    with wave.open(f'{HERE}/tkmix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/tkmix.wav',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUTF], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)): ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait(); print('done', OUTF, END)
