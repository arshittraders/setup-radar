"""Story lines in the client's cloned voice (ElevenLabs API; key from env, never printed). Falls back to free edge-tts.
python3 news/el_tts.py script.json OUTDIR VOICE_ID"""
import sys, os, json, asyncio, urllib.request
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VID = sys.argv[3] if len(sys.argv) > 3 else ''; KEY = os.environ.get('ELEVENLABS_API_KEY', '')
lines = [(f'i{k}', f"{it['city']}। {it['text']}") for k, it in enumerate(S['items'])]
def el(txt, path):
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{VID}?output_format=mp3_44100_128', method='POST',
        data=json.dumps({'text': txt, 'model_id': 'eleven_multilingual_v2', 'voice_settings': {'stability': 0.45, 'similarity_boost': 0.75, 'style': 0.3, 'use_speaker_boost': True, 'speed': 1.05}}).encode(),
        headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    open(path, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
done = False
if KEY and VID:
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
