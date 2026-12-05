import sys, subprocess, numpy as np
import styles10 as S
name = sys.argv[1]; st = S.activate(name)
FPS = 24; T0, T1 = 0.45, 10.8
frames = [int(round((T0 + k / FPS) * FPS)) for k in range(int((T1 - T0) * FPS))]
def fr(n): return S.frame(n, st)
ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', '24', '-i', '-',
                       '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', f'clip_{name}.mp4'], stdin=subprocess.PIPE)
from multiprocessing import Pool
with Pool(2) as p:
    for k, f in enumerate(p.imap(fr, frames, chunksize=4)):
        ff.stdin.write(f.tobytes())
ff.stdin.close(); ff.wait(); print('done', name, flush=True)
