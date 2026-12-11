// 11 Dec 2026 — sources: Business Standard / IANS close (Sensex 84,605.19 +765.42, Nifty 25,921.80 +202.35), India TV (gap-down open, Fed hike),
// Angel One (MCX gold 9:15 AM ₹1,25,687 −2.09%), market brief (Brent $89.09 −1.21% morning). Intraday line = illustrative shape only.
module.exports = {
  date: '11 Dec 2026', variant: 2,
  scenes: [
    `<div class="tag" data-pop="0.1">📈 AAJ KA MARKET</div>
     <div class="big">Market ka<br><span class="grad">U-TURN!</span> 🔄</div>
     <div class="card row" data-pop="0.6"><div class="lbl">Sensex</div><div class="chg up" data-pulse>▲ <span data-count="765" data-at="0.7"></span> pts</div></div>
     <div class="note" data-pop="1.2">Subah girawat → shaam ko chhalaang</div>`,
    `<div class="tag" data-pop="0.1">🌅 SUBAH 9:15</div>
     <div class="card" data-pop="0.2" style="text-align:center"><div style="font-size:90px">🇺🇸🏦</div><div class="lbl" style="margin-top:10px">US Federal Reserve</div><div class="val" style="font-size:70px">Rate <span class="grad">+0.25%</span></div></div>
     <div style="font-size:80px" data-pop="1.0">⬇️</div>
     <div class="card row" data-pop="1.3"><div class="lbl">Nifty open</div><div class="chg dn">▼ <span data-count="129" data-at="1.4"></span> pts</div></div>
     <div class="note" data-pop="1.8">Gap-down opening</div>`,
    `<div class="tag" data-pop="0.1">⚡ DOPAHAR KE BAAD</div>
     <div class="card" data-pop="0.2"><svg width="100%" viewBox="0 0 900 420">
       <line x1="20" y1="210" x2="880" y2="210" stroke="#cfd5ea" stroke-width="4" stroke-dasharray="14 12"/>
       <text x="24" y="196" font-size="26" fill="#8a92a8">Kal ka close</text>
       <path data-draw="0.3" data-len="1400" d="M20 260 C 120 300, 200 330, 280 300 S 420 250, 500 200 S 660 110, 760 80 S 860 70, 880 66" fill="none" stroke="url(#g)" stroke-width="12" stroke-linecap="round"/>
       <defs><linearGradient id="g"><stop offset="0" stop-color="#e2334b"/><stop offset=".45" stop-color="#ff7a18"/><stop offset="1" stop-color="#0a9b55"/></linearGradient></defs>
       <text x="660" y="140" font-size="30" font-weight="700" fill="#0a9b55">Recovery 🚀</text></svg>
       <div class="note" style="text-align:center">Sirf samjhane ke liye graph</div></div>
     <div class="row" style="gap:20px;flex-wrap:wrap;justify-content:center"><div class="chip" data-pop="1.4">🚗 Auto ▲</div><div class="chip" data-pop="1.8">🏦 Bank ▲</div><div class="chip" data-pop="2.2">₹ Rupaya +51 paise</div></div>`,
    `<div class="tag" data-pop="0.1">🔔 CLOSING BELL</div>
     <div class="card" data-pop="0.2"><div class="row"><div class="lbl">SENSEX</div><div class="chg up">▲ 0.91%</div></div><div class="val"><span data-count="84605" data-at="0.3"></span></div><div class="lbl" style="color:#0a9b55">+765 points</div></div>
     <div class="card" data-pop="1.4"><div class="row"><div class="lbl">NIFTY 50</div><div class="chg up">▲ 0.79%</div></div><div class="val"><span data-count="25922" data-at="1.5"></span></div><div class="lbl" style="color:#0a9b55">+202 points</div></div>`,
    `<div class="tag" data-pop="0.1">🪙 GOLD & 🛢️ CRUDE</div>
     <div class="card" data-pop="0.2"><div class="row"><div class="lbl">🪙 MCX Gold (subah)</div><div class="chg dn">▼ 2.09%</div></div><div class="val">₹<span data-count="125687" data-at="0.3"></span></div><div class="note">per 10 gram · Feb future</div></div>
     <div class="card" data-pop="1.6"><div class="row"><div class="lbl">🛢️ Brent Crude (subah)</div><div class="chg dn">▼ 1.2%</div></div><div class="val">$<span data-count="89.09" data-dec="2" data-at="1.7"></span></div><div class="note">per barrel</div></div>`,
    `<div class="tag" data-pop="0.1">💡 AAJ KI SEEKH</div>
     <div style="font-size:150px" data-pulse>💡</div>
     <div class="card" data-pop="0.4" style="text-align:center"><div class="big" style="font-size:64px">Gap-down ≠<br><span class="grad">girawat wala din</span></div><div class="lbl" style="margin-top:18px">Khabar par ghabrao mat —<br>poore din ki chaal dekho 👀</div></div>`,
    `<div style="font-size:150px" data-pulse>🔔</div>
     <div class="big">Roz ka market<br><span class="grad">aasaan bhasha mein</span></div>
     <div class="chip" data-pop="0.6" style="font-size:52px;background:linear-gradient(90deg,#ff3d77,#7b5cff);color:#fff">FOLLOW karo ➕</div>
     <div class="note" data-pop="1.0">Educational only · Not investment advice</div>`
  ]
};
