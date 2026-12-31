"""edge-tts: lines.json -> OUT/<name>.mp3 (free Microsoft neural voice)."""
import sys, json, asyncio, edge_tts
LINES = json.load(open(sys.argv[1]))
# workflow aise call karta hai: tts.py lines.json <voice> <outdir>
V = sys.argv[2] if len(sys.argv) > 2 else "hi-IN-MadhurNeural"
OUT = sys.argv[3] if len(sys.argv) > 3 else "out"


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
