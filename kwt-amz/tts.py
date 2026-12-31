"""edge-tts: lines.json -> OUT/<name>.mp3 (free Microsoft neural voice)."""
import sys, json, asyncio, edge_tts
LINES = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
V = sys.argv[3] if len(sys.argv) > 3 else "hi-IN-MadhurNeural"


async def go():
    for it in LINES:
        for k in range(6):
            try:
                await edge_tts.Communicate(it["text"], V, rate="+6%").save(f"{OUT}/{it['name']}.mp3")
                print("ok", it["name"], flush=True)
                break
            except Exception as e:
                print("retry", it["name"], e, flush=True)
                await asyncio.sleep(3)

asyncio.run(go())
