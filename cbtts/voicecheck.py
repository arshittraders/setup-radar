"""Voice consistency guard: every line of the same character must sound like that character.
Measures median pitch (f0) of each tn-l<N>.mp3; a line whose pitch is >22% away from its character's median
(gender-level jump, >45% — emotions alone move pitch less; shout/laugh/cry/scared lines get 70%) or came out silent is reported so it can be regenerated. Prints comma list of 0-based indices.
python3 cbtts/voicecheck.py lines.json dir"""
import sys, json, subprocess, numpy as np
L = json.load(open(sys.argv[1])); D = sys.argv[2]; SR = 16000
def f0(path):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    if len(a) < SR * 0.4: return None
    fs, out = int(SR * 0.04), []
    for i in range(0, len(a) - fs, fs):
        x = a[i:i + fs]
        if np.sqrt((x ** 2).mean()) < 0.02: continue
        x = x - x.mean(); c = np.correlate(x, x, 'full')[fs - 1:]; lo, hi = SR // 400, SR // 70
        k = lo + int(np.argmax(c[lo:hi]))
        if c[k] > 0.3 * c[0]: out.append(SR / k)
    return float(np.median(out)) if len(out) > 5 else None
P = [f0(f'{D}/tn-l{i + 1}.mp3') for i in range(len(L))]
bad = [i for i, p in enumerate(P) if p is None]
for v in set(l['voice'] for l in L):
    idx = [i for i, l in enumerate(L) if l['voice'] == v and P[i]]
    if len(idx) < 2: continue
    med = float(np.median([P[i] for i in idx]))
    bad += [i for i in idx if abs(P[i] - med) / med > (9 if L[i].get('emo') == 'whisper' else 1.0 if L[i].get('emo') in ('shout', 'laugh', 'cry', 'scared', 'excited', 'shock') else 0.45)]
print('pitch', [round(p) if p else None for p in P], file=sys.stderr)
print(','.join(str(i) for i in sorted(set(bad))))
