"""Setup Radar: owner's free clone voice — emotional source wav → Chatterbox VC (MIT) → mp3 (+ speed-up).
python3 shorts/vc_files.py ref.wav TEMPO src1.wav:dst1.mp3 src2.wav:dst2.mp3 ..."""
import sys, subprocess, torch, torchaudio as ta
from chatterbox.vc import ChatterboxVC
ref, tempo, pairs = sys.argv[1], sys.argv[2], [p.split(':', 1) for p in sys.argv[3:]]
m = ChatterboxVC.from_pretrained(device="cpu")
for src, dst in pairs:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "24000", "/tmp/vc_src.wav"], check=True)
    w = m.generate(audio="/tmp/vc_src.wav", target_voice_path=ref)
    if w.dim() == 1: w = w.unsqueeze(0)
    ta.save("/tmp/vc_out.wav", w, m.sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/vc_out.wav", "-af", f"atempo={tempo},loudnorm=I=-16:TP=-1.5", "-b:a", "160k", dst], check=True)
    print("vc", dst, round(w.shape[-1] / m.sr / float(tempo), 2), flush=True)
