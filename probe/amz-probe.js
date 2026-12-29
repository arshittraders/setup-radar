const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ locale: 'en-IN', userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36', viewport: { width: 1366, height: 900 } });
  const A = 'B0HJH86B1G', M = 'A1ZCQCUFWJLAXV';
  for (const u of [`https://www.amazon.in/dp/${A}`, `https://www.amazon.in/gp/product/${A}?smid=${M}`, `https://www.amazon.in/dp/${A}?th=1&psc=1`,
    `https://www.amazon.in/s?k=CSK+Kitchenware+Window+Container+Airtight`, `https://www.amazon.in/s?me=${M}`, `https://www.amazon.in/gp/offer-listing/${A}`]) {
    const p = await ctx.newPage();
    try { const r = await p.goto(u, { waitUntil: 'domcontentloaded', timeout: 45000 }); await p.waitForTimeout(2500);
      const d = await p.evaluate((A) => ({ t: document.title.slice(0, 90), title: (document.querySelector('#productTitle') || {}).textContent?.trim().slice(0, 90) || '',
        body: document.body.innerText.replace(/\s+/g, ' ').slice(0, 260), hasAsin: document.documentElement.innerHTML.includes(A),
        results: [...document.querySelectorAll('[data-asin]')].map(e => e.getAttribute('data-asin')).filter(Boolean).slice(0, 25).join(',') }), A);
      console.log('PW', u, r && r.status(), JSON.stringify(d));
    } catch (e) { console.log('PW', u, 'ERR', e.message.slice(0, 120)); }
    await p.close();
  }
  await b.close();
})();
