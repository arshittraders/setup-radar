"""Setup Radar: turn every scene mp3 into Himanshu's own (free) cloned voice — Chatterbox VC (MIT), keeps timing/emotion of the source.
python3 shorts/vc_files.py ref.wav a0.mp3 a1.mp3 ... outro.mp3   (files are replaced in place)"""
import sys, subprocess, torch, torchaudio as ta
from chatterbox.vc import ChatterboxVC
ref, files = sys.argv[1], sys.argv[2:]
m = ChatterboxVC.from_pretrained(device="cpu")
for f in files:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-ar", "24000", "/tmp/vc_src.wav"], check=True)
    w = m.generate(audio="/tmp/vc_src.wav", target_voice_path=ref)
    if w.dim() == 1: w = w.unsqueeze(0)
    ta.save("/tmp/vc_out.wav", w, m.sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/vc_out.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "160k", f], check=True)
    print("vc", f, round(w.shape[-1] / m.sr, 2), flush=True)
