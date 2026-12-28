const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ locale: 'en-IN', userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36', viewport: { width: 1366, height: 900 } });
  for (const a of ['B0HX3FM9P5', 'B0HWDBG8VN']) {
    const p = await ctx.newPage();
    try {
      const r = await p.goto('https://www.amazon.in/dp/' + a, { waitUntil: 'domcontentloaded', timeout: 45000 });
      const d = await p.evaluate(() => ({ title: (document.querySelector('#productTitle') || {}).textContent?.trim().slice(0, 80) || '', captcha: /captcha|Type the characters/i.test(document.body.innerText.slice(0, 3000)),
        imgs: (document.documentElement.innerHTML.match(/"hiRes":"https/g) || []).length, bullets: document.querySelectorAll('#feature-bullets li').length,
        aplus: !!document.querySelector('#aplus .aplus-module, .aplus-v2, #aplus_feature_div img'), price: (document.querySelector('.a-price .a-offscreen') || {}).textContent || '',
        reviews: (document.querySelector('#acrCustomerReviewText') || {}).textContent || '' }));
      console.log('PW', a, r && r.status(), JSON.stringify(d));
    } catch (e) { console.log('PW', a, 'ERR', e.message.slice(0, 120)); }
    await p.close();
  }
  await b.close();
})();
