# Affiliate product reel (free, code-made). python3 aff/render.py aff/reels/aff-01.json OUT.mp4 [--still 1,5,9]
# Spec: voice/segs (cb-vc clone), images{name:[path, crop x0,y0,x1,y1]}, scenes[{line, img|imgs, zoom?, focus?, punch, cap}], keyword, title, accent.
import json, os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(sys.argv[1])); OUT = sys.argv[2]
STILL = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')] if '--still' in sys.argv else None
W, H, FPS = 1080, 1920, 30
SPD = float(SPEC.get('atempo', 1.08)); GAP = 0.18; TAIL = 2.2
FD = os.path.join(ROOT, 'dfg', 'fonts')
def F(n, s): return ImageFont.truetype(os.path.join(FD, n), s)
INK = (34, 26, 22); CREAM = (251, 246, 238); WHITE = (255, 255, 255)
ACC = tuple(SPEC.get('accent', [214, 92, 38])); ACC2 = tuple(SPEC.get('accent2', [176, 130, 56]))
def ease(x): x = max(0., min(1., x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0., min(1., x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------- images ----------
IM = {}
for k, (p, box) in SPEC['images'].items():
    IM[k] = Image.open(p if os.path.isabs(p) else os.path.join(ROOT, p)).convert('RGB').crop(tuple(box))
BG = {}
def bg_for(k):
    if k not in BG:
        im = IM[k]; s = max(W / im.width, H / im.height) * 1.1
        b = im.resize((int(im.width * s), int(im.height * s))).filter(ImageFilter.GaussianBlur(40))
        b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
        BG[k] = Image.blend(b, Image.new('RGB', (W, H), CREAM), 0.55)
    return BG[k]

# ---------- voice ----------
SR = 44100; scenes = SPEC['scenes']
if SPEC.get('voice') and os.path.exists(os.path.join(ROOT, SPEC['voice'])):
    full = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', os.path.join(ROOT, SPEC['voice']), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32)
    SEGS = json.load(open(os.path.join(ROOT, SPEC['segs']))); clips = []
    for sc in scenes:
        a, b = SEGS[sc['line']]; seg = full[int(max(0, a - 0.02) * SR):int((b + 0.05) * SR)]
        p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                            f'atempo={SPD},silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse',
                            '-f', 'f32le', '-'], input=seg.tobytes(), capture_output=True, check=True)
        clips.append(np.frombuffer(p.stdout, np.float32).copy())
else:  # stills before the voice exists
    clips = [np.zeros(int(SR * max(2.2, len(sc['cap']) / 14)), np.float32) for sc in scenes]
durs = [len(c) / SR + GAP for c in clips]; durs[-1] += TAIL
starts = np.cumsum([0.2] + durs[:-1]); starts[0] = 0.0; durs[0] += 0.2
TOT = float(starts[-1] + durs[-1]); NF = int(TOT * FPS)
VST = [s + (0.2 if i == 0 else 0) for i, s in enumerate(starts)]
print('total', round(TOT, 2), [round(d, 2) for d in durs], flush=True)
def cap_words(i):
    ws = scenes[i]['cap'].split(); d = len(clips[i]) / SR; wt = [max(2, len(w.strip('*.,!?—:'))) + 1.5 for w in ws]; T = sum(wt); t = VST[i]; out = []
    for w, k in zip(ws, wt): dd = d * k / T; out.append((w, t, t + dd)); t += dd
    return out
CAPS = [cap_words(i) for i in range(len(scenes))]

# ---------- drawing ----------
def card(base, im, box, t, zoom=(1.0, 1.08), focus=(0.5, 0.5), r=46):
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    z = zoom[0] + (zoom[1] - zoom[0]) * t
    s = max(bw / im.width, bh / im.height) * z; iw, ih = int(im.width * s), int(im.height * s)
    fx, fy = focus; cx = int(fx * iw - bw / 2); cy = int(fy * ih - bh / 2)
    cx = max(0, min(iw - bw, cx)); cy = max(0, min(ih - bh, cy))
    ph = im.resize((iw, ih), Image.LANCZOS).crop((cx, cy, cx + bw, cy + bh))
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 18, x1, y1 + 18), r, fill=90)
    base.paste((60, 40, 20), (0, 0), sh.filter(ImageFilter.GaussianBlur(26)))
    m = Image.new('L', (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), r, fill=255)
    base.paste(ph, (x0, y0), m)
    ImageDraw.Draw(base).rounded_rectangle((x0, y0, x1, y1), r, outline=WHITE, width=8)

def pill(d, cx, y, txt, font, fill, fg, pad=34, h=None):
    tw = d.textlength(txt, font=font); h = h or font.size + 34
    d.rounded_rectangle((cx - tw / 2 - pad, y, cx + tw / 2 + pad, y + h), h // 2, fill=fill)
    d.text((cx, y + h / 2), txt, font=font, fill=fg, anchor='mm')

def punch(base, txt, t, y=1160, size=78):
    if not txt: return
    a = back(t * 2.2); d = ImageDraw.Draw(base); FN = 'Poppins-Bold.ttf' if '₹' in txt else 'ArchivoBlack-Regular.ttf'; f = F(FN, size)
    tw = d.textlength(txt, font=f)
    while tw > 960: size -= 4; f = F(FN, size); tw = d.textlength(txt, font=f)
    lay = Image.new('RGBA', (W, 220), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle((W / 2 - tw / 2 - 36, 30, W / 2 + tw / 2 + 36, 30 + size + 50), 30, fill=ACC + (255,))
    ld.text((W / 2, 30 + (size + 50) / 2), txt, font=f, fill=WHITE, anchor='mm')
    sc = max(0.01, a); lay = lay.resize((int(W * sc), int(220 * sc))).rotate(-2 * (1 - min(1, a)) - 1.5, expand=False)
    base.paste(lay, (int(W / 2 - lay.width / 2), int(y - 30 * sc)), lay)

def captions(d, tt):
    i = max(k for k in range(len(scenes)) if starts[k] <= tt) if tt >= 0 else 0
    ws = CAPS[i]; lines, cur = [], []
    for w in ws:
        if cur and sum(len(x[0]) + 1 for x in cur) + len(w[0]) > 19: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    act = [l for l in lines if l[0][1] <= tt + 0.05] or [lines[0]]; ln = act[-1]
    f = F('Poppins-Bold.ttf', 62); txt = [w[0].replace('*', '') for w in ln]
    tw = sum(d.textlength(x + ' ', font=f) for x in txt); x = W / 2 - tw / 2; y = 1395
    d.rounded_rectangle((x - 30, y - 14, x + tw + 14, y + 88), 26, fill=(255, 255, 255))
    for (w, a, b), s in zip(ln, txt):
        on = a <= tt; col = ACC if w.startswith('*') else (INK if on else (170, 160, 150))
        d.text((x, y), s, font=f, fill=col); x += d.textlength(s + ' ', font=f)

def header(d):
    f = F('Poppins-Bold.ttf', 40); pill(d, W / 2, 236, SPEC.get('title', 'DEAL'), f, INK, WHITE, h=78)
    d.text((W / 2, 336), SPEC.get('disclose', '#ad · affiliate link'), font=F('Poppins-Medium.ttf', 28), fill=(120, 105, 95), anchor='mm')

def frame(n):
    tt = n / FPS; i = max(k for k in range(len(scenes)) if starts[k] <= tt); sc = scenes[i]
    lt = tt - starts[i]; u = lt / durs[i]; imgs = sc.get('imgs') or [sc['img']]
    base = bg_for(imgs[0]).copy(); d = ImageDraw.Draw(base); header(d)
    slide = ease(lt * 3.2); off = int((1 - slide) * 140)
    if sc.get('type') == 'end':
        card(base, IM[imgs[0]], (150, 400 + off, 930, 1000 + off), u, (1.0, 1.06), r=40); d = ImageDraw.Draw(base)
        pill(d, W / 2, 1040, 'COMMENT KARO', F('ArchivoBlack-Regular.ttf', 62), INK, WHITE, h=110)
        k = back((lt - 0.3) * 2); f = F('ArchivoBlack-Regular.ttf', int(150 * max(0.05, k)))
        pulse = 1 + 0.04 * np.sin(lt * 7)
        bw = int(max(560, d.textlength(SPEC['keyword'], font=F('ArchivoBlack-Regular.ttf', 150)) + 90) * pulse); d.rounded_rectangle((W / 2 - bw / 2, 1170, W / 2 + bw / 2, 1360), 40, fill=ACC)
        d.text((W / 2, 1265), SPEC['keyword'], font=f, fill=WHITE, anchor='mm')
        d.text((W / 2, 1400), 'Link DM mein aayega 📩'.replace(' 📩', ''), font=F('Poppins-Bold.ttf', 52), fill=INK, anchor='mm')
        return np.asarray(base)
    if len(imgs) == 2:
        gap = 30; w2 = (980 - gap) // 2
        for k, nm in enumerate(imgs):
            o = int((1 - ease((lt - 0.25 * k) * 3.2)) * 160)
            card(base, IM[nm], (50 + k * (w2 + gap), 420 + o, 50 + k * (w2 + gap) + w2, 1120 + o), u, sc.get('zoom', [1.0, 1.1]), tuple(sc.get('focus', [0.5, 0.5])), r=36)
    else:
        card(base, IM[imgs[0]], (90, 400 + off, 990, 1130 + off), u, sc.get('zoom', [1.0, 1.1]), tuple(sc.get('focus', [0.5, 0.5])))
    punch(base, sc.get('punch'), lt - 0.15, y=sc.get('py', 1170))
    d = ImageDraw.Draw(base); captions(d, tt)
    return np.asarray(base)

if STILL:
    for s in STILL:
        Image.fromarray(frame(min(NF - 1, int(s * FPS)))).save(f'{OUT}-{s:g}.png')
    print('stills ok'); sys.exit()

# ---------- audio: own soft pop loop ----------
N = int(TOT * SR) + SR; voice = np.zeros(N, np.float32)
for c, st in zip(clips, VST): k = int(st * SR); voice[k:k + len(c)] += c[:N - k]
rng = np.random.RandomState(SPEC.get('seed', 3)); mus = np.zeros(N, np.float32)
bpm = 104; beat = 60 / bpm; bar = beat * 4; root = [220.0, 246.9, 261.6, 196.0][SPEC.get('seed', 3) % 4]
MAJ = [0, 2, 4, 5, 7, 9, 11]; prog = [[0, 5, 3, 4], [5, 3, 0, 4]][SPEC.get('seed', 3) % 2]
def deg(dg): return root * 2 ** ((MAJ[dg % 7] + 12 * (dg // 7)) / 12)
def add(s0, sig):
    if 0 <= s0 < N: L = min(len(sig), N - s0); mus[s0:s0 + L] += sig[:L]
kt = np.arange(int(0.3 * SR)) / SR; KICK = (np.sin(2 * np.pi * (50 + 110 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)).astype(np.float32)
HAT = (np.diff(rng.randn(2400), prepend=0) * np.exp(-np.arange(2400) / 260)).astype(np.float32)
mel = [rng.choice([0, 2, 4, 7, 9, -1]) for _ in range(16)]
for k in range(int(TOT / beat) + 2):
    s0 = int(k * beat * SR); c = prog[(k // 4) % 4]
    if k % 2 == 0: add(s0, 0.5 * KICK)
    add(int((k + .5) * beat * SR), 0.06 * HAT)
    m = mel[k % 16]
    if m >= 0:
        fr = root * 2 ** ((m + 12) / 12); pt = np.arange(int(0.5 * SR)) / SR
        add(s0, (0.09 * (np.sin(2 * np.pi * fr * pt) + 0.3 * np.sin(4 * np.pi * fr * pt)) * np.exp(-pt * 6)).astype(np.float32))
for k in range(int(TOT / bar) + 1):
    s0 = int(k * bar * SR); L = int(bar * SR); pt = np.arange(L) / SR; c = prog[k % 4]
    env = np.minimum(1, pt * 3) * np.minimum(1, (bar - pt) * 3)
    add(s0, (0.035 * env * sum(np.sin(2 * np.pi * deg(c + j) * pt) for j in (0, 2, 4))).astype(np.float32))
duck = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(8000) / 8000, 'same')
mus = mus / (np.abs(mus).max() + 1e-6) * 0.5
mixd = voice / (np.abs(voice).max() + 1e-6) * 0.95 + mus * (1 - 0.55 * np.clip(duck * 3, 0, 1))
mixd = mixd / (np.abs(mixd).max() + 1e-6) * 0.9
AUD = OUT + '.f32'; open(AUD, 'wb').write(mixd[:int(TOT * SR)].astype(np.float32).tobytes())
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', AUD, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-maxrate', '4500k',
                      '-bufsize', '9000k', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k',
                      '-ac', '2', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for n in range(NF): p.stdin.write(frame(n).tobytes())
p.stdin.close(); p.wait(); os.remove(AUD); print('ok', OUT, round(TOT, 1), 's')
