import asyncio, json, sys, edge_tts
E = json.load(open(sys.argv[1])); V = sys.argv[2]; out = sys.argv[3]
async def main():
    for ep, L in E.items():
        for i, t in enumerate(L):
            for k in range(6):   # edge-tts sometimes drops the connection: retry, then fail loudly
                try:
                    await edge_tts.Communicate(t, V, rate="+12%", pitch="+3Hz").save(f"{out}/{ep}_l{i:02d}.mp3"); break
                except Exception as e:
                    print("retry", ep, i, k, repr(e)[:120], flush=True); await asyncio.sleep(4 + 5 * k)
            else: raise SystemExit(f"no audio: {ep} {i} {t}")
asyncio.run(main())
