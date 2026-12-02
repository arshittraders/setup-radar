import sys, asyncio
from playwright.async_api import async_playwright
async def main(urls, out):
    res = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for k, u in enumerate(urls):
            pg = await b.new_page(viewport={"width":1200,"height":2000})
            try:
                await pg.goto(u, wait_until="domcontentloaded", timeout=90000); await pg.wait_for_timeout(15000)
                for _ in range(15): await pg.mouse.wheel(0, 3000); await pg.wait_for_timeout(500)
                t = await pg.inner_text("body")
                links = await pg.eval_on_selector_all("a[href]", "els=>els.map(e=>e.innerText.trim().slice(0,60)+' | '+e.href)")
                res.append(f"##### {u}\n{t}\n=== LINKS ===\n" + "\n".join(links))
                await pg.screenshot(path=f"{out}-{k}.png", full_page=True)
            except Exception as e: res.append(f"##### {u}\nERR {e}")
            await pg.close()
        await b.close()
    open(out, "w").write("\n\n".join(res))
asyncio.run(main(sys.argv[1].split(), sys.argv[2]))
