// Full public check of one ASIN on amazon.in (Playwright). Usage: ASIN=... node probe/amz-report.js
const { chromium } = require('playwright');
const ASIN = process.env.ASIN; const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ locale: 'en-IN', userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36', viewport: { width: 1366, height: 900 } });
  const p = await ctx.newPage(); const out = { asin: ASIN };
  await p.goto('https://www.amazon.in/dp/' + ASIN, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(2500);
  out.dp = await p.evaluate(() => {
    const T = (s) => (document.querySelector(s)?.textContent || '').replace(/\s+/g, ' ').trim(); const H = document.documentElement.innerHTML;
    const det = {}; document.querySelectorAll('#productDetails_techSpec_section_1 tr, #productDetails_detailBullets_sections1 tr, #detailBullets_feature_div li, #productOverview_feature_div tr').forEach((r) => { const t = r.innerText.replace(/\s+/g, ' ').trim(); const m = t.split(/\s*[:\u200f\u200e]+\s*/); if (m.length >= 2) det[m[0].slice(0, 40)] = m.slice(1).join(' ').slice(0, 160); });
    return { captcha: /Type the characters|captcha/i.test(document.body.innerText.slice(0, 2000)), title: T('#productTitle'), brand: T('#bylineInfo'), price: T('.priceToPay .a-offscreen') || T('.a-price .a-offscreen'), mrp: T('.basisPrice .a-offscreen') || T('.a-price.a-text-price .a-offscreen'), discount: T('.savingsPercentage'),
      rating: T('#acrPopover .a-icon-alt') || T('#acrPopover'), reviews: T('#acrCustomerReviewText'), boughtMonth: T('#social-proofing-faceout-title-tk_bought'), availability: T('#availability'), seller: T('#sellerProfileTriggerId') || T('#merchantInfoFeature_feature_div') || T('#merchant-info'), shipsFrom: T('#fulfillerInfoFeature_feature_div'),
      bullets: [...document.querySelectorAll('#feature-bullets li span.a-list-item, #featurebullets_feature_div li span.a-list-item')].map((x) => x.textContent.trim()).filter(Boolean),
      images: (H.match(/"hiRes":"https/g) || []).length, videos: (H.match(/"videoURL"|"isVideo":true/g) || []).length, aplus: !!document.querySelector('#aplus .aplus-module, .aplus-v2, #aplus_feature_div img'), brandStory: !!document.querySelector('#aplusBrandStory_feature_div .aplus-module, [data-cel-widget*="brand-story"]'),
      description: T('#productDescription').slice(0, 600), variations: document.querySelectorAll('#twister li, #inline-twister-row-size_name li, #variation_size_name li, #variation_color_name li').length,
      coupon: T('#couponBadgeRegularVpc') || T('#promoPriceBlockMessage_feature_div'), badge: T('#acBadge_feature_div') || T('.ac-badge-wrapper'), bsrText: (document.body.innerText.match(/Best Sellers Rank[^\n]*\n?[^\n]*/i) || [''])[0].replace(/\s+/g, ' ').slice(0, 240), details: det,
      offersCount: T('#olpLinkWidget_feature_div') || T('#aod-ingress-link'), delivery: T('#mir-layout-DELIVERY_BLOCK') .slice(0, 160) };
  });
  // keywords from title
  const t = (out.dp.title || '').toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter((w) => w.length > 2 && !['for', 'and', 'with', 'the', 'pack', 'pcs'].includes(w));
  const brandW = (out.dp.brand || '').toLowerCase().replace(/visit the|store|brand:/g, '').trim().split(/\s+/)[0];
  const core = t.filter((w) => w !== brandW);
  const kws = [...new Set([core.slice(0, 3).join(' '), 'toilet cleaner hanger', 'toilet bowl freshener', 'toilet cleaner', 'toilet freshener', 'toilet rim block', 'toilet cleaner block', core.slice(0, 2).join(' ')].filter((x) => x && x.split(' ').length >= 2))].slice(0, 7);
  out.search = [];
  for (const k of kws) {
    try {
      const res = { kw: k, rank: null, sponsoredMe: false, top: [] };
      for (let pg = 1; pg <= 2; pg++) {
        await p.goto(`https://www.amazon.in/s?k=${encodeURIComponent(k)}&page=${pg}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(1800);
        const r = await p.evaluate((pg) => { const L = []; let org = 0; const total = (document.body.innerText.match(/of over ([\d,]+) results|([\d,]+) results for/i) || []); document.querySelectorAll('div[data-component-type="s-search-result"][data-asin]').forEach((d) => { const a = d.getAttribute('data-asin'); if (!a) return; const sp = /Sponsored/i.test(d.innerText.slice(0, 300)); if (!sp) org++;
          const rv = [...d.querySelectorAll('[aria-label*="rating"]')].map((x) => x.getAttribute('aria-label')).join(' '); const n = (rv.match(/([\d,]+)\s*rating/i) || [])[1];
          L.push({ a, sp, pos: sp ? null : org + (pg - 1) * 48, t: (d.querySelector('h2')?.textContent || '').trim().slice(0, 70), price: (d.querySelector('.a-price .a-offscreen')?.textContent || '').replace(/[^\d.]/g, ''), rating: parseFloat((d.querySelector('.a-icon-alt')?.textContent || '')) || 0, reviews: n ? +n.replace(/,/g, '') : 0, bought: ((d.innerText.match(/([\d.,]+K?\+?) bought in past month/i) || [])[1] || '') }); }); return { L, total: total[1] || total[2] || '' }; }, pg);
        if (pg === 1) { res.total = r.total; res.top = r.L.filter((x) => !x.sp).slice(0, 10); }
        const me = r.L.filter((x) => x.a === process.env.ASIN); if (me.some((x) => x.sp)) res.sponsoredMe = true; const o = me.find((x) => !x.sp); if (o && !res.rank) res.rank = o.pos;
        if (res.rank) break;
      }
      out.search.push(res);
    } catch (e) { out.search.push({ kw: k, err: e.message.slice(0, 80) }); }
  }
  console.log('REPORT_JSON ' + JSON.stringify(out));
  await b.close();
})();
