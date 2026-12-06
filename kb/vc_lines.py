"""Same-voice guard: convert every narrator line to ONE fixed reference clip of the same narrator (Chatterbox VC, MIT).
python3 kb/vc_lines.py ref.wav OUTDIR in1.mp3 in2.mp3 ...  → OUTDIR/<name>.mp3"""
import sys, os, subprocess, torch, torchaudio as ta
from chatterbox.vc import ChatterboxVC
ref, OUT, files = sys.argv[1], sys.argv[2], sys.argv[3:]
m = ChatterboxVC.from_pretrained(device="cpu")
for f in files:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-ar", "24000", "/tmp/src.wav"], check=True)
    w = m.generate(audio="/tmp/src.wav", target_voice_path=ref)
    if w.dim() == 1: w = w.unsqueeze(0)
    ta.save("/tmp/vc.wav", w, m.sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/vc.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "160k", os.path.join(OUT, os.path.basename(f))], check=True)
    print(f, round(w.shape[-1] / m.sr, 2), flush=True)
