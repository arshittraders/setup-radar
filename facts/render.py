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
def frame(n):
    tt = n / FPS; i = max([k for k in range(len(SC)) if starts[k] <= tt] or [0]); s = SC[i]; lt = tt - starts[i]; u = lt / durs[i]
    base = kb(s['img'], u, s.get('zoom', [1.04, 1.16]), s.get('focus', [0.5, 0.5]))
    if lt < 0.25 and i > 0:  # quick flash cut
        base = Image.blend(base, Image.new('RGB', (W, H), WHITE), (0.25 - lt) / 0.25 * 0.5)
    base.paste(BLACK, (0, 0), GRAD); d = ImageDraw.Draw(base)
    # brand pill
    fb = F('ArchivoBlack-Regular.ttf', 40); bt = SPEC.get('brand', 'FACT SUTRA'); tw = d.textlength(bt, font=fb)
    d.rounded_rectangle((W / 2 - tw / 2 - 40, 236, W / 2 + tw / 2 + 40, 306), 35, fill=YEL); d.text((W / 2, 271), bt, font=fb, fill=INK, anchor='mm')
    if s.get('type') == 'end':
        k = back((lt - 0.1) * 2.2); f = F('ArchivoBlack-Regular.ttf', int(110 * max(0.05, k)))
        d.text((W / 2, 820), SPEC['end']['a'], font=f, fill=WHITE, anchor='mm', stroke_width=8, stroke_fill=INK)
        f2 = F('ArchivoBlack-Regular.ttf', int(96 * max(0.05, back((lt - 0.4) * 2.2))))
        bw = d.textlength(SPEC['end']['b'], font=F('ArchivoBlack-Regular.ttf', 96)) + 80; pul = 1 + 0.04 * np.sin(lt * 7)
        d.rounded_rectangle((W / 2 - bw / 2 * pul, 900, W / 2 + bw / 2 * pul, 1040), 40, fill=ACC); d.text((W / 2, 970), SPEC['end']['b'], font=f2, fill=WHITE, anchor='mm')
    else:
        # headline punch
        a = back((lt - 0.05) * 2.4); txt = s.get('head', ''); size = 92; f = F('ArchivoBlack-Regular.ttf', size)
        while d.textlength(txt, font=f) > 960: size -= 4; f = F('ArchivoBlack-Regular.ttf', size)
        lay = Image.new('RGBA', (W, 200), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.text((W / 2, 100), txt, font=f, fill=YEL, anchor='mm', stroke_width=9, stroke_fill=INK)
        sc = max(0.01, a); lay = lay.resize((int(W * sc), int(200 * sc)))
        base.paste(lay, (int(W / 2 - lay.width / 2), int(390 - 100 * sc + 100)), lay); d = ImageDraw.Draw(base)
    # captions (word highlight)
    ws = CAPS[i]; lines, cur = [], []
    for w in ws:
        if cur and sum(len(x[0]) + 1 for x in cur) + len(w[0]) > 18: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    act = [l for l in lines if l[0][1] <= tt + 0.05] or [lines[0]]; ln = act[-1]
    fc = F('Poppins-Bold.ttf', 72); txt = [w[0].replace('*', '') for w in ln]
    tw = sum(d.textlength(x + ' ', font=fc) for x in txt); x = W / 2 - tw / 2; y = 1250 if s.get('type') != 'end' else 1150
    for (w, a0, b0), st in zip(ln, txt):
        on = a0 <= tt; col = YEL if (w.startswith('*') and on) else (WHITE if on else (200, 200, 200))
        if on and tt < b0: col = YEL
        d.text((x, y), st, font=fc, fill=col, stroke_width=7, stroke_fill=INK); x += d.textlength(st + ' ', font=fc)
    # progress bar
    d.rectangle((0, H - 10, int(W * tt / TOT), H), fill=YEL)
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
