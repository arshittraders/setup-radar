import asyncio, json, os, subprocess, edge_tts
D = json.load(open("english/lines.json")); O = "english/out"; os.makedirs(O, exist_ok=True)
async def say(text, voice, path, rate="+0%"):
    for k in range(8):
        try: return await say1(text, voice, path, rate, k % 2 == 0)
        except Exception as e: print("retry", k, voice, e); await asyncio.sleep(3 + 4 * k)
    raise SystemExit("tts failed " + voice)
async def say1(text, voice, path, rate, wb):
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary") if wb else edge_tts.Communicate(text, voice, rate=rate); words = []
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] in ("WordBoundary", "SentenceBoundary"): words.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    return words
def sil(s, p): subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t",str(s),p], check=True)
def cat(parts, out):
    open("/tmp/l.txt","w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","/tmp/l.txt","-ar","24000","-ac","1","-c:a","libmp3lame","-b:a","96k",out], check=True)
async def main():
    meta = {}
    for k, t in D["ads"].items():
        for v in ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"):
            n = f"ad-{k}-{v.split('-')[2][:5].lower()}"; meta[n] = await say(t, v, f"{O}/{n}.mp3", "+8%")
    sil(0.8, "/tmp/s.wav"); parts = []
    for i, (t, v) in enumerate(D["sample"]):
        await say(t, v, f"/tmp/a{i}.mp3", "-5%"); subprocess.run(["ffmpeg","-v","error","-y","-i",f"/tmp/a{i}.mp3","-ar","24000","-ac","1",f"/tmp/a{i}.wav"]); parts += [f"/tmp/a{i}.wav", "/tmp/s.wav"]
    cat(parts, f"{O}/sample-interview.mp3"); parts = []
    for i, (en, hi) in enumerate(D["sample_day"]):
        for j, (t, v, r) in enumerate([(en, "en-IN-NeerjaNeural", "-8%"), (hi, "hi-IN-SwaraNeural", "+0%"), (en, "en-IN-NeerjaNeural", "-20%")]):
            p = f"/tmp/d{i}{j}"; await say(t, v, p + ".mp3", r); subprocess.run(["ffmpeg","-v","error","-y","-i",p+".mp3","-ar","24000","-ac","1",p+".wav"]); parts += [p + ".wav", "/tmp/s.wav"]
    cat(parts, f"{O}/sample-day.mp3")
    json.dump(meta, open(f"{O}/ad-words.json", "w"), ensure_ascii=False)
asyncio.run(main())
for f in sorted(os.listdir(O)): print(f, os.path.getsize(f"{O}/{f}"))
