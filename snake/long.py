"""Join 10 rendered snake rounds into one 16:9 episode.
python3 snake/long.py plan.json ROUNDS_DIR OUT_DIR VOICE_DIR
ROUNDS_DIR has r<i>.mp4 + r<i>.mp4.json. Writes OUT_DIR/out.mp4, thumb.jpg, chapters.txt, meta.json, best.json (2 funniest rounds for shorts)."""
import sys, os, json, subprocess, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
plan = json.load(open(sys.argv[1])); RD, OUT, VOICE = sys.argv[2], sys.argv[3], sys.argv[4]
os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1080; EP = plan['episode']; R = random.Random(plan['seed'])
def font(sz): return ImageFont.truetype(os.path.join(HERE, 'fonts', 'Poppins-Bold.ttf'), sz)
def run(*a): subprocess.run(list(a), check=True)
def dur(f): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip() or 0)
def ctext(d, y, txt, f, fill, stroke=8):
    w = d.textlength(txt, font=f); d.text(((W - w) / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

rounds = []
for r in plan['rounds']:
    f = os.path.join(RD, f"r{r['i']}.mp4")
    if os.path.exists(f) and os.path.exists(f + '.json') and dur(f) > 5:
        m = json.load(open(f + '.json')); rounds.append({**r, 'file': f, 'meta': m, 'len': dur(f)})
if len(rounds) < 4: sys.exit('too few rounds rendered: %d' % len(rounds))

def card(png, secs, out, voice=None):
    """still card + optional voice line, same codec params as the rounds (1920x1080 30fps, aac mono 44.1k)"""
    a = ['-f', 'lavfi', '-t', str(secs), '-i', 'anullsrc=r=44100:cl=mono'] if not voice else ['-i', voice]
    run('ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', '30', '-t', str(secs), '-i', png, *a,
        '-filter_complex', f"[0:v]zoompan=z='min(1.0+on/900,1.06)':d={int(secs * 30)}:s={W}x{H}:fps=30,format=yuv420p[v];[1:a]apad,atrim=0:{secs},aformat=sample_rates=44100:channel_layouts=mono[a]",
        '-map', '[v]', '-map', '[a]', '-t', str(secs), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-c:a', 'aac', '-b:a', '160k', out)

# background = a frame from the most action-packed round, blurred
best = sorted(rounds, key=lambda r: -(len(r['meta']['kills']) + (3 if r['meta'].get('over') is not None else 0) + R.random() * 0.5))
b0 = best[0]; kt = (b0['meta']['kills'] or [b0['len'] / 2])[min(1, len(b0['meta']['kills']) - 1) if b0['meta']['kills'] else 0] + 0.25
run('ffmpeg', '-v', 'error', '-y', '-ss', str(kt), '-i', b0['file'], '-frames:v', '1', '/tmp/sn_bg.jpg')
bg = Image.open('/tmp/sn_bg.jpg').convert('RGB')

# intro card
im = bg.filter(ImageFilter.GaussianBlur(10)); im = Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), 0.45); d = ImageDraw.Draw(im)
ctext(d, 250, 'SAANP SIGMA', font(170), (90, 255, 140), 12)
ctext(d, 470, f'EPISODE {EP}  -  10 ROUNDS', font(84), (255, 255, 255))
ctext(d, 610, 'Kitne kill honge? End tak dekho!', font(64), (255, 225, 60))
im.save('/tmp/sn_intro.png'); card('/tmp/sn_intro.png', 3.2, '/tmp/sn_c0.mp4')

# outro card with a CTA line in the commentary voice
lines = json.load(open(os.path.join(VOICE, 'lines.json'))); cta = [l for l in lines if l['cat'] == 'cta'] or lines
lc = R.choice([l for l in cta if 'subscribe' in l['text'].lower()] or cta)
im = bg.filter(ImageFilter.GaussianBlur(14)); im = Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), 0.55); d = ImageDraw.Draw(im)
ctext(d, 260, 'SUBSCRIBE KARO', font(150), (255, 60, 80), 12)
ctext(d, 470, 'Roz naya episode  -  shaam 5:30 baje', font(72), (255, 255, 255))
ctext(d, 600, 'Sabse funny round kaunsa tha? Comment karo', font(58), (255, 225, 60))
im.save('/tmp/sn_outro.png'); card('/tmp/sn_outro.png', max(5.0, lc['dur'] + 1.5), '/tmp/sn_c1.mp4', os.path.join(VOICE, lc['file']))

# concat (re-encode once: rounds + cards share params, so filter concat is safe)
parts = ['/tmp/sn_c0.mp4'] + [r['file'] for r in rounds] + ['/tmp/sn_c1.mp4']
with open('/tmp/sn_list.txt', 'w') as f:
    for p in parts: f.write(f"file '{os.path.abspath(p)}'\n")
run('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', '/tmp/sn_list.txt', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p',
    '-r', '30', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-movflags', '+faststart', os.path.join(OUT, 'out.mp4'))

# chapters (YouTube: first at 0:00, each >= 10 s)
def ts(x): x = int(x); return f'{x // 60}:{x % 60:02d}'
t = 0.0; ch = [f'{ts(0)} Intro']; t += dur('/tmp/sn_c0.mp4')
for r in rounds:
    k = len(r['meta']['kills']); tag = ' - noob twist 😱' if r['meta'].get('over') is not None else ' - clear ✅'
    ch.append(f"{ts(t)} Round {r['i'] + 1}: {k} kills{tag}"); t += r['len']
ch.append(f'{ts(t)} Outro')
open(os.path.join(OUT, 'chapters.txt'), 'w').write('\n'.join(ch) + '\n')
D = dur(os.path.join(OUT, 'out.mp4')); json.dump({'duration': round(D, 2), 'rounds': len(rounds)}, open(os.path.join(OUT, 'meta.json'), 'w'))

# thumbnail 1280x720: action frame + channel mascot + huge text
th = bg.crop((200, 175, 1640, 985)).resize((1280, 720)); th = ImageEnhance.Brightness(th.filter(ImageFilter.GaussianBlur(5))).enhance(0.55); d = ImageDraw.Draw(th)
top = R.choice([('SIGMA vs', '9 NOOBS'), ('NOOB NE', 'MAAR DIYA'), ('10 ROUNDS', '1 SAANP'), ('SABKO', 'KHA GAYA'), ('END DEKHO', 'HASTE RAHOGE')])
mp = os.path.join(HERE, 'brand', 'mascot.png')
if os.path.exists(mp):
    m = Image.open(mp).resize((520, 520)); glow = Image.new('RGBA', (580, 580), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([0, 0, 579, 579], fill=(255, 200, 40, 200))
    glow = glow.filter(ImageFilter.GaussianBlur(18)); th.paste(glow, (-20, 170), glow); th.paste(m, (10, 200), m)
def tt(x, y, txt, sz, fill):
    f = font(sz); w = d.textlength(txt, font=f); x = (1280 - w) / 2 if x is None else x - w / 2
    d.text((x, y), txt, font=f, fill=fill, stroke_width=11, stroke_fill=(0, 0, 0))
tt(820, 120, top[0], 104, (255, 255, 255)); tt(820, 250, top[1], 118, (255, 215, 40))
tt(820, 470, f'EPISODE {EP}', 80, (90, 255, 140))
th.save(os.path.join(OUT, 'thumb.jpg'), quality=90)

# 2 funniest rounds -> shorts (prefer twist rounds: the noob ending is the funniest part)
pick = sorted(rounds, key=lambda r: -((4 if r['meta'].get('over') is not None else 0) + len(r['meta']['kills']) + len(r['meta'].get('lines', [])) * 0.3))[:2]
json.dump([{k: r[k] for k in ('i', 'seed', 'twist', 'dur')} for r in pick], open(os.path.join(OUT, 'best.json'), 'w'))
print('episode', D, 's,', len(rounds), 'rounds; shorts from', [r['i'] + 1 for r in pick])
