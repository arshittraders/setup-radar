"""edge-tts for the bulletin: script.json → OUT/intro.mp3, OUT/i0.mp3 …, OUT/outro.mp3 (free Microsoft neural voice)"""
import sys, json, asyncio, edge_tts
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; V = sys.argv[3] if len(sys.argv) > 3 else 'hi-IN-MadhurNeural'
lines = [('intro', S['intro'])] + [(f'i{k}', f"{it['city']}: {it['text']}") for k, it in enumerate(S['items'])] + [('outro', S['outro'])]
async def go():
    for n, txt in lines:
        for k in range(6):
            try: await edge_tts.Communicate(txt, V, rate='+8%').save(f'{OUT}/{n}.mp3'); break
            except Exception as e: print('retry', n, e); await asyncio.sleep(3)
asyncio.run(go())
