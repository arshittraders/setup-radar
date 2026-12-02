import sys, asyncio
from playwright.async_api import async_playwright
async def main(u, out):
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width":1200,"height":2000})
        await pg.goto(u, wait_until="domcontentloaded", timeout=90000); await pg.wait_for_timeout(15000)
        for _ in range(15): await pg.mouse.wheel(0, 3000); await pg.wait_for_timeout(600)
        t = await pg.inner_text("body")
        links = await pg.eval_on_selector_all("a[href]", "els=>els.map(e=>e.innerText.trim().slice(0,60)+' | '+e.href)")
        open(out,"w").write(t + "\n\n=== LINKS ===\n" + "\n".join(links)); await pg.screenshot(path=out+".png", full_page=True); await b.close()
asyncio.run(main(sys.argv[1], sys.argv[2]))
