"""Keep the EMOTION of an expressive source voice, swap the timbre to the owner's voice (Chatterbox VC, MIT).
python3 cbtts/vc.py ref.wav "Voice1,Voice2" NLINES TAG  → TAG-<voice>.mp3 + TAG-<voice>-segs.json + TAG-<voice>-src.mp3"""
import sys, json, subprocess, torch, torchaudio as ta
from chatterbox.vc import ChatterboxVC
ref, VOICES, N, TAG = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), sys.argv[4]
m = ChatterboxVC.from_pretrained(device="cpu")
for v in VOICES:
    parts, srcs, segs, t = [], [], [], 0.0
    gap = torch.zeros(1, int(m.sr * 0.45))
    for i in range(N):
        src = f"src/{v}-{i}.wav"
        w = m.generate(audio=src, target_voice_path=ref)
        if w.dim() == 1: w = w.unsqueeze(0)
        d = w.shape[-1] / m.sr; segs.append([round(t, 2), round(t + d, 2)]); t += d + 0.45
        parts += [w, gap]; print(v, i, round(d, 2), flush=True)
        s, sr = ta.load(src); srcs += [ta.functional.resample(s, sr, m.sr), gap]
    ta.save("vc.wav", torch.cat(parts, -1), m.sr); ta.save("src.wav", torch.cat(srcs, -1), m.sr)
    for a, b in (("vc.wav", f"{TAG}-{v}.mp3"), ("src.wav", f"{TAG}-{v}-src.mp3")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "160k", b], check=True)
    json.dump(segs, open(f"{TAG}-{v}-segs.json", "w"))
