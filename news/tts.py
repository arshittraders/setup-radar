"""edge-tts for the bulletin: script.json → OUT/intro.mp3, OUT/i0.mp3 …, OUT/outro.mp3 (free Microsoft neural voice)"""
import sys, json, asyncio, edge_tts
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; V = sys.argv[3] if len(sys.argv) > 3 else 'hi-IN-MadhurNeural'
lines = [('intro', S['intro'])] + [(f'i{k}', f"{it['city']}: {it['text']}") for k, it in enumerate(S['items'])] + [('outro', S['outro'])]
import os, urllib.request
EL_KEY, EL_VOICE = os.environ.get('ELEVENLABS_API_KEY', ''), os.environ.get('EL_VOICE', '')
def el(txt, path):   # cloned voice via ElevenLabs API (key only from the Actions secret; never printed)
    req = urllib.request.Request(f'https://api.elevenlabs.io/v1/text-to-speech/{EL_VOICE}?output_format=mp3_44100_128', method='POST',
        data=json.dumps({'text': txt, 'model_id': 'eleven_multilingual_v2', 'voice_settings': {'stability': 0.55, 'similarity_boost': 0.85, 'style': 0.15}}).encode(),
        headers={'xi-api-key': EL_KEY, 'Content-Type': 'application/json'})
    open(path, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
if EL_KEY and EL_VOICE:
    try:
        for n, txt in lines: el(txt, f'{OUT}/{n}.mp3')
        print('voice: elevenlabs clone'); sys.exit(0)
    except Exception as e: print('elevenlabs failed, using free voice:', str(e)[:120])
async def go():
    for n, txt in lines:
        for k in range(6):
            try: await edge_tts.Communicate(txt, V, rate='+8%').save(f'{OUT}/{n}.mp3'); break
            except Exception as e: print('retry', n, e); await asyncio.sleep(3)
asyncio.run(go())
