"""edge-tts per line: lines.json = [{id, text, voice, rate, pitch}] -> OUT/<id>.mp3 (free Microsoft neural voices)"""
import json, sys, asyncio, edge_tts
L = json.load(open(sys.argv[1])); out = sys.argv[3]
async def go():
    for l in L:
        for k in range(6):
            try:
                await edge_tts.Communicate(l['text'], l.get('voice', sys.argv[2]), rate=l.get('rate', '+0%'), pitch=l.get('pitch', '+0Hz')).save(f"{out}/{l['id']}.mp3"); break
            except Exception as e: print('retry', l['id'], e); await asyncio.sleep(3)
asyncio.run(go())
