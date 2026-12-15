# Fact Sutra reel: full-screen free SDXL images (no faces) + Bunty-VC voice + word captions + own music.
# python3 facts/render.py SPEC.json OUT.mp4 [--still 1,5]
# SPEC: voice, segs, brand, scenes[{line, img, head, cap, zoom?, focus?}], end{a,b}
import json, os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(sys.argv[1])); OUT = sys.argv[2]
STILL = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')] if '--still' in sys.argv else None
W, H, FPS, SR = 1080, 1920, 30, 44100
FD = os.path.join(ROOT, 'dfg', 'fonts')
def F(n, s): return ImageFont.truetype(os.path.join(FD, n), s)
def P(p): return p if os.path.isabs(p) else os.path.join(ROOT, p)
YEL = (255, 214, 0); WHITE = (255, 255, 255); INK = (20, 16, 30); ACC = tuple(SPEC.get('accent', [255, 90, 40]))
def ease(x): x = max(0., min(1., x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0., min(1., x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
SC = SPEC['scenes']; GAP = 0.15; SPD = float(SPEC.get('atempo', 1.06))
vp = P(SPEC.get('voice', '_'))
if os.path.exists(vp):
    full = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', vp, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32)
    SEGS = json.load(open(P(SPEC['segs']))); clips = []
    for s in SC:
        a, b = SEGS[s['line']]; seg = full[int(max(0, a - 0.02) * SR):int((b + 0.06) * SR)]
        p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                            f'atempo={SPD},silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse',
                            '-f', 'f32le', '-'], input=seg.tobytes(), capture_output=True, check=True)
        clips.append(np.frombuffer(p.stdout, np.float32).copy())
else:
    clips = [np.zeros(int(SR * max(2.5, len(s['cap']) / 14)), np.float32) for s in SC]
durs = [len(c) / SR + GAP for c in clips]; durs[-1] += 1.8
starts = [0.15]; [starts.append(starts[-1] + d) for d in durs[:-1]]
TOT = starts[-1] + durs[-1]; NF = int(TOT * FPS); print('total', round(TOT, 2), flush=True)
def cap_words(i):
    ws = SC[i]['cap'].split(); d = len(clips[i]) / SR; wt = [max(2, len(w.strip('*.,!?—:'))) + 1.5 for w in ws]; T = sum(wt); t = starts[i]; out = []
    for w, k in zip(ws, wt): dd = d * k / T; out.append((w, t, t + dd)); t += dd
    return out
CAPS = [cap_words(i) for i in range(len(SC))]
IMG = {}
def img(name):
    if name not in IMG:
        im = Image.open(P(name)).convert('RGB'); s = max(W / im.width, H / im.height); IMG[name] = im.resize((int(im.width * s) + 2, int(im.height * s) + 2), Image.LANCZOS)
    return IMG[name]
GRAD = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(GRAD)
for y in range(H):
    a = 0
    if y < 420: a = int(150 * (1 - y / 420))
    if y > 1000: a = max(a, int(190 * min(1, (y - 1000) / 700)))
    gd.line([(0, y), (W, y)], fill=a)
BLACK = Image.new('RGB', (W, H), (0, 0, 0))
def kb(name, u, zoom, focus):
    im = img(name); z = zoom[0] + (zoom[1] - zoom[0]) * u
    w, h = int(W * z), int(H * z); fx, fy = focus
    big = im.resize((max(w, im.width) if z > 1.001 else im.width, max(h, im.height) if z > 1.001 else im.height)) if z > 1.001 else im
    big = im.resize((int(im.width * z), int(im.height * z)), Image.BILINEAR)
    cx = int(max(0, min(big.width - W, fx * big.width - W / 2))); cy = int(max(0, min(big.height - H, fy * big.height - H / 2)))
    return big.crop((cx, cy, cx + W, cy + H))
BGL = Image.new('RGB', (W, H)); _d = ImageDraw.Draw(BGL)
for y in range(H): t = y / H; _d.line([(0, y), (W, y)], fill=(int(255 - 6 * t), int(248 - 20 * t), int(226 - 40 * t)))
for k in range(0, W + H, 90): _d.line([(k, 0), (k - H, H)], fill=(250, 238, 205), width=18)
LOGO = None
def card(base, im, box, u, zoom, focus, r=40):
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0; z = zoom[0] + (zoom[1] - zoom[0]) * u
    sc = max(bw / im.width, bh / im.height) * z; iw, ih = int(im.width * sc), int(im.height * sc)
    cx = int(max(0, min(iw - bw, focus[0] * iw - bw / 2))); cy = int(max(0, min(ih - bh, focus[1] * ih - bh / 2)))
    ph = im.resize((iw, ih), Image.BILINEAR).crop((cx, cy, cx + bw, cy + bh))
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle((x0 + 6, y0 + 20, x1 + 6, y1 + 20), r, fill=110)
    base.paste((90, 60, 20), (0, 0), sh.filter(ImageFilter.GaussianBlur(24)))
    m = Image.new('L', (bw, bh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, bw - 1, bh - 1), r, fill=255); base.paste(ph, (x0, y0), m)
    ImageDraw.Draw(base).rounded_rectangle((x0, y0, x1, y1), r, outline=(255, 255, 255), width=10)
def frame(n):
    tt = n / FPS; i = max([k for k in range(len(SC)) if starts[k] <= tt] or [0]); s = SC[i]; lt = tt - starts[i]; u = lt / durs[i]
    base = BGL.copy(); d = ImageDraw.Draw(base)
    fb = F('ArchivoBlack-Regular.ttf', 38); bt = SPEC.get('brand', 'FACT SUTRA'); tw = d.textlength(bt, font=fb)
    d.rounded_rectangle((W / 2 - tw / 2 - 40, 226, W / 2 + tw / 2 + 40, 294), 34, fill=INK); d.text((W / 2, 260), bt, font=fb, fill=YEL, anchor='mm')
    nsc = len(SC); dx = 34
    for k in range(nsc):
        x = W / 2 - (nsc - 1) * dx / 2 + k * dx; d.ellipse((x - 9, 318, x + 9, 336), fill=ACC if k <= i else (225, 210, 180))
    if s.get('type') == 'end':
        card(base, img(s['img']), (240, 440, 840, 1040), u, (1.0, 1.08), (0.5, 0.5), r=300); d = ImageDraw.Draw(base)
        k = back((lt - 0.1) * 2.2); f = F('ArchivoBlack-Regular.ttf', int(104 * max(0.05, k)))
        d.text((W / 2, 1110), SPEC['end']['a'], font=f, fill=INK, anchor='mm')
        bw = d.textlength(SPEC['end']['b'], font=F('ArchivoBlack-Regular.ttf', 84)) + 90; pul = 1 + 0.04 * np.sin(lt * 7)
        f2 = F('ArchivoBlack-Regular.ttf', int(84 * max(0.05, back((lt - 0.4) * 2.2))))
        d.rounded_rectangle((W / 2 - bw / 2 * pul, 1180, W / 2 + bw / 2 * pul, 1310), 40, fill=ACC); d.text((W / 2, 1245), SPEC['end']['b'], font=f2, fill=WHITE, anchor='mm')
        return np.asarray(base)
    a = back((lt - 0.02) * 2.6); txt = s.get('head', ''); size = 84; f = F('ArchivoBlack-Regular.ttf', size)
    while d.textlength(txt, font=f) > 940: size -= 4; f = F('ArchivoBlack-Regular.ttf', size)
    lay = Image.new('RGBA', (W, 170), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); tw = ld.textlength(txt, font=f)
    ld.rounded_rectangle((W / 2 - tw / 2 - 34, 25, W / 2 + tw / 2 + 34, 25 + size + 44), 26, fill=YEL)
    ld.text((W / 2, 25 + (size + 44) / 2), txt, font=f, fill=INK, anchor='mm')
    sc = max(0.01, a); lay = lay.resize((int(W * sc), int(170 * sc))).rotate(-1.5, expand=False)
    base.paste(lay, (int(W / 2 - lay.width / 2), int(360 + 85 * (1 - sc))), lay)
    off = int((1 - ease(lt * 3)) * 120)
    card(base, img(s['img']), (110, 560 + off, 970, 1200 + off), u, s.get('zoom', [1.0, 1.1]), s.get('focus', [0.5, 0.5])); d = ImageDraw.Draw(base)
    ws = CAPS[i]; lines, cur = [], []
    for w in ws:
        if cur and sum(len(x[0]) + 1 for x in cur) + len(w[0]) > 20: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    act = [l for l in lines if l[0][1] <= tt + 0.05] or [lines[0]]; ln = act[-1]
    fc = F('Poppins-Bold.ttf', 60); txt = [w[0].replace('*', '') for w in ln]
    tw = sum(d.textlength(x + ' ', font=fc) for x in txt); x = W / 2 - tw / 2; y = 1262
    d.rounded_rectangle((x - 34, y - 16, x + tw + 20, y + 92), 30, fill=WHITE, outline=(235, 215, 170), width=4)
    for (w, a0, b0), st in zip(ln, txt):
        on = a0 <= tt; col = ACC if w.startswith('*') else (INK if on else (175, 165, 150))
        d.text((x, y), st, font=fc, fill=col); x += d.textlength(st + ' ', font=fc)
    d.rectangle((0, H - 10, int(W * tt / TOT), H), fill=ACC)
    return np.asarray(base)
if STILL:
    for t in STILL: Image.fromarray(frame(min(NF - 1, int(t * FPS)))).save(f'{OUT}-{t:g}.png')
    print('stills ok'); sys.exit()
N = int(TOT * SR) + SR; voice = np.zeros(N, np.float32)
for c, s0 in zip(clips, starts): k = int(s0 * SR); voice[k:k + len(c)] += c[:N - k]
# own music: curious pizzicato + soft pad, 100 bpm
rng = np.random.RandomState(SPEC.get('seed', 5)); mus = np.zeros(N, np.float32); bpm = 100; beat = 60 / bpm
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [[62, 65, 69], [58, 62, 65], [60, 64, 67], [57, 61, 64]]
def add(s0, sig):
    if 0 <= s0 < N: L = min(len(sig), N - s0); mus[s0:s0 + L] += sig[:L]
for k in range(int(TOT / (beat / 2)) + 2):
    ch = prog[(k // 8) % 4]; s0 = int(k * beat / 2 * SR); t = np.arange(int(0.35 * SR)) / SR
    if rng.rand() < 0.75:
        m = ch[rng.randint(3)] + 12 * rng.choice([0, 1]); add(s0, (0.12 * np.sin(2 * np.pi * note(m) * t) * np.exp(-t * 14)).astype(np.float32))
    if k % 2 == 0:
        kt = np.arange(int(0.2 * SR)) / SR; add(s0, (0.25 * np.sin(2 * np.pi * (55 + 80 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 14) * (1 if k % 4 == 0 else 0.4)).astype(np.float32))
for k in range(int(TOT / (beat * 4)) + 1):
    ch = prog[k % 4]; s0 = int(k * beat * 4 * SR); L = int(beat * 4 * SR); t = np.arange(L) / SR; env = np.minimum(1, t * 2) * np.minimum(1, (beat * 4 - t) * 2)
    add(s0, (0.03 * env * sum(np.sin(2 * np.pi * note(m - 12) * t) for m in ch)).astype(np.float32))
duck = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(8000) / 8000, 'same')
mus = mus / (np.abs(mus).max() + 1e-6) * 0.42
mix = voice / (np.abs(voice).max() + 1e-6) * 0.95 + mus * (1 - 0.5 * np.clip(duck * 3, 0, 1))
mix = (mix / (np.abs(mix).max() + 1e-6) * 0.9)[:int(TOT * SR)].astype(np.float32)
AUD = OUT + '.f32'; open(AUD, 'wb').write(mix.tobytes())
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', AUD, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p',
                      '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-t', f'{TOT:.2f}', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for n in range(NF): p.stdin.write(frame(n).tobytes())
p.stdin.close(); p.wait(); os.remove(AUD); print('ok', OUT, round(TOT, 1))
