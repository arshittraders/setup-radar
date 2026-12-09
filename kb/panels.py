"""Cut a storyboard grid into panels by detecting the dark borders, then upscale (lanczos + light sharpen).
python3 kb/panels.py grid.png OUTDIR → OUTDIR/p1.png … (row-major)"""
import sys, subprocess, numpy as np
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB'); a = np.asarray(im).astype(np.float32); OUT = sys.argv[2]
dark = a.max(2) < 60
def runs(frac):   # content intervals along an axis = runs of lines that are NOT mostly dark
    ok = frac < 0.6; out = []; s = None
    for i, v in enumerate(ok):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i)); s = None
    if s is not None: out.append((s, len(ok)))
    return [r for r in out if r[1] - r[0] > len(ok) * 0.12]
cols = runs(dark.mean(0)); rows = runs(dark.mean(1))
import os, json as _j   # manual override for grids with light frames: COLS='[[31,367],[400,735]]' ROWS='[[25,447],...]'
if os.environ.get('COLS'): cols = _j.loads(os.environ['COLS'])
if os.environ.get('ROWS'): rows = _j.loads(os.environ['ROWS'])
print('cols', cols, 'rows', rows)
k = 0
for (y0, y1) in rows:
    for (x0, x1) in cols:
        k += 1; m = 4   # shave a few px of border bleed
        p = im.crop((x0 + m, y0 + m, x1 - m, y1 - m)); p.save('/tmp/pp.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/pp.png', '-vf', 'scale=iw*3:ih*3:flags=lanczos,unsharp=5:5:0.6:5:5:0.0', f'{OUT}/p{k}.png'], check=True)
        print(k, p.size)
