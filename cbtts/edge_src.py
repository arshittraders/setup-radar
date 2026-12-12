"""Fallback source voice when Gemini TTS is out of quota (429): edge-tts per line, then Chatterbox VC keeps the channel's fixed voice.
python3 cbtts/edge_src.py lines.json VOICE OUTPATTERN   (OUTPATTERN e.g. 'src/Charon-{i}.wav' (0-based) or 'kb/a11/raw/tn-l{n}.mp3' (1-based))"""
import sys, json, asyncio, subprocess, os, edge_tts
L = json.load(open(sys.argv[1])); V = sys.argv[2]; P = sys.argv[3]
RATE = '-4%'
if '@' in V: V, RATE = V.split('@', 1)   # e.g. hi-IN-MadhurNeural@+12%
L = [x for x in L if not (isinstance(x, dict) and str(x.get('id', '')).startswith('sample'))]
async def one(t, out):
    for a in range(5):
        try:
            await edge_tts.Communicate(t, V, rate=RATE).save('/tmp/e.mp3'); break
        except Exception as e: print('retry', a, e); await asyncio.sleep(3 * (a + 1))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/e.mp3', '-ac', '1', '-ar', '24000', out], check=True)
for i, x in enumerate(L):
    t = x['text'] if isinstance(x, dict) else x
    out = P.format(i=i, n=i + 1); os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    if os.path.exists(out) and os.path.getsize(out) > 1000: print(i, 'keep'); continue
    asyncio.run(one(t, out)); print(i, 'edge ok', out, flush=True)
