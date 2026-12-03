"""Story lines in the client's cloned voice (ElevenLabs API; key from env, never printed). Falls back to free edge-tts.
python3 news/el_tts.py script.json OUTDIR VOICE_ID"""
import sys, os, json, asyncio, urllib.request
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VID = sys.argv[3] if len(sys.argv) > 3 else ''; KEY = os.environ.get('ELEVENLABS_API_KEY', '')
lines, prev = [], None
for k, it in enumerate(S['items']):   # say the town only when it changes (the town is on screen anyway)
    c = (it.get('city') or '').strip(); lines.append((f'i{k}', f"{c}। {it['text']}" if c and c != prev else it['text'])); prev = c
def el(txt, path):
    if not KEY:   # public-repo run: ElevenLabs via the Studio function (OIDC) — key never leaves Supabase
        import subprocess, base64
        json.dump({'voice_id': VID, 'text': txt}, open('/tmp/elreq.json', 'w'), ensure_ascii=False)
        r = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'call.js'), 'w_el', '/tmp/elreq.json'], capture_output=True, text=True)
        if r.returncode: raise RuntimeError(r.stderr[:200])
        open(path, 'wb').write(base64.b64decode(json.loads(r.stdout)['mp3'])); return
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VID}?output_format=mp3_44100_128', method='POST',
        data=json.dumps({'text': txt, 'model_id': 'eleven_multilingual_v2', 'voice_settings': {'stability': 0.45, 'similarity_boost': 0.75, 'style': 0.3, 'use_speaker_boost': True, 'speed': 1.05}}).encode(),
        headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    open(path, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
done = False
if VID and (KEY or os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL')):
    import time
    for attempt in range(4):   # client clone is required — retry before ever falling back
        try:
            for n, txt in lines: el(txt, f'{OUT}/{n}.mp3')
            done = True; print('voice: client clone'); break
        except Exception as e: print('elevenlabs try', attempt + 1, 'failed:', str(e)[:150]); time.sleep(20)
if not done:
    import edge_tts
    async def go():
        for n, txt in lines:
            for k in range(5):
                try: await edge_tts.Communicate(txt, 'hi-IN-MadhurNeural', rate='+8%').save(f'{OUT}/{n}.mp3'); break
                except Exception as e: await asyncio.sleep(3)
    asyncio.run(go()); print('voice: free')
