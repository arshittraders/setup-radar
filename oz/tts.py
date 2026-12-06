# OrthoZing FREE fallback voice (Microsoft edge-tts) when Gemini TTS is unavailable.
# lines.json: {"<tag>": {"voice": "hi-IN-MadhurNeural", "rate": "+0%", "pitch": "+0Hz", "lines": ["...", ...]}} → out/<tag>_lNN.mp3
import asyncio, json, sys, time, edge_tts
E = json.load(open(sys.argv[1])); out = sys.argv[3]
async def main():
    for tag, c in E.items():
        for i, t in enumerate(c["lines"]):
            for a in range(5):
                try:
                    await edge_tts.Communicate(t, c.get("voice", sys.argv[2]), rate=c.get("rate", "+0%"), pitch=c.get("pitch", "+0Hz")).save(f"{out}/{tag}_l{i:02d}.mp3"); break
                except Exception as e:
                    print(tag, i, "retry", e); time.sleep(5 * (a + 1))
asyncio.run(main())
