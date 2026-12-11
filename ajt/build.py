#!/usr/bin/env python3
"""Aarav Jaiswal Trader — build one daily short (script + scenes) from live market data.
usage: python3 ajt/build.py <role close|learn> <outdir> [episode_no]
writes <outdir>/lines.json (Devanagari voice lines), scenes.js (HTML per line, for ajt/render.js), meta.json (title/caption)."""
import json, sys, os, random, datetime as dt, urllib.request

role, out = sys.argv[1], sys.argv[2]; ep = int(sys.argv[3]) if len(sys.argv) > 3 else 1
os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); now = dt.datetime.now(IST)
rnd = random.Random(now.strftime('%Y%m%d') + role)
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
date_s = f"{now.day} {MON[now.month-1]} {now.year}"

def yf(sym, rng='5d', iv='1d'):
    u = f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval={iv}'
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    r = json.load(urllib.request.urlopen(req, timeout=20))['chart']['result'][0]
    q = r['indicators']['quote'][0]; ts = r['timestamp']
    rows = [(t, c) for t, c in zip(ts, q['close']) if c is not None]
    return r['meta'], rows
import urllib.parse

def quote(sym):
    meta, rows = yf(sym)
    last_t, last = rows[-1]; prev = rows[-2][1] if len(rows) > 1 else meta.get('chartPreviousClose')
    day = dt.datetime.fromtimestamp(last_t, IST).date()
    return {'last': last, 'prev': prev, 'chg': last - prev, 'pct': (last - prev) / prev * 100, 'day': day}

def ind(n, d=0):  # Indian digit grouping
    s = f"{abs(n):.{d}f}"; i, _, f = s.partition('.'); i = i[-3:] if len(i) <= 3 else (lambda a: ','.join([a[:-3][::-1][k:k+2][::-1] for k in range(0, len(a[:-3]), 2)][::-1]) + ',' + a[-3:])(i)
    return ('-' if n < 0 else '') + i + ('.' + f if f else '')
def arrow(x): return '▲' if x >= 0 else '▼'
def cls(x): return 'up' if x >= 0 else 'dn'
def hi_dir(x): return 'चढ़कर' if x >= 0 else 'गिरकर'
def pts(x): return f"{ind(abs(round(x)))} अंक"

lessons = json.load(open(os.path.join(HERE, 'lessons.json'), encoding='utf-8'))
L = lessons[(ep * 7 + (0 if role == 'learn' else 3)) % len(lessons)]

Q = {}
for k, s in [('nifty', '^NSEI'), ('sensex', '^BSESN'), ('bank', '^NSEBANK'), ('gold', 'GC=F'), ('crude', 'BZ=F'), ('usd', 'INR=X')]:
    try: Q[k] = quote(s)
    except Exception as e: print('quote fail', k, e)
traded_today = 'nifty' in Q and Q['nifty']['day'] == now.date()
if role == 'close' and not traded_today: role = 'learn'   # holiday / weekend → lesson video

lines, scenes = [], []
def add(line, html): lines.append(line); scenes.append(html)
def card(lbl, val, chg, note=''):
    return f'<div class="card" data-pop="{0.2 + 0.9 * card.n}"><div class="row"><div class="lbl">{lbl}</div><div class="chg {cls(chg[0])}">{arrow(chg[0])} {chg[1]}</div></div><div class="val">{val}</div>{f"<div class=note>{note}</div>" if note else ""}</div>'
card.n = 0

if role == 'close':
    n, s, b = Q['nifty'], Q['sensex'], Q.get('bank')
    big = abs(n['pct']) >= 0.8; up = n['pct'] >= 0
    hooks = ([f"आज market में ज़बरदस्त तेज़ी! Nifty {pts(n['chg'])} ऊपर। पूरा हाल एक मिनट में!", f"हरे निशान वाला दिन! Sensex {pts(s['chg'])} उछला। आइए देखें क्यों!"] if big and up else
             [f"आज market में भारी गिरावट! Nifty {pts(n['chg'])} टूटा। घबराओ मत, पूरी बात समझो!", f"लाल निशान वाला दिन! Sensex {pts(s['chg'])} नीचे। एक मिनट में पूरा हाल!"] if big else
             [f"आज market ने हल्की बढ़त दिखाई। Nifty {pts(n['chg'])} ऊपर बंद हुआ। पूरा हाल एक मिनट में!", f"धीमी पर हरी चाल! Sensex {pts(s['chg'])} ऊपर। आज क्या हुआ, देखो!"] if up else
             [f"आज market थोड़ा फिसला। Nifty {pts(n['chg'])} नीचे बंद। पूरा हाल एक मिनट में!", f"हल्की गिरावट वाला दिन। Sensex {pts(s['chg'])} नीचे। आइए समझें!"])
    title_word = ('तेज़ी' if up else 'गिरावट') if big else ('हल्की बढ़त' if up else 'हल्की गिरावट')
    add(rnd.choice(hooks), f'<div class="tag" data-pop="0.1">📈 AAJ KA MARKET</div><div class="big">Market mein<br><span class="grad">{"TEZI" if up and big else "GIRAWAT" if big else "HALKI " + ("BADHAT" if up else "GIRAWAT")}</span> {"🚀" if up else "🔻"}</div>'
        f'<div class="card row" data-pop="0.6"><div class="lbl">Nifty 50</div><div class="chg {cls(n["chg"])}" data-pulse>{arrow(n["chg"])} <span data-count="{abs(round(n["chg"]))}" data-at="0.7"></span> pts</div></div><div class="note" data-pop="1.2">{date_s} · closing update</div>')
    # intraday Nifty chart (real 5-min data)
    try:
        _, rows = yf('^NSEI', '1d', '5m'); ys = [c for _, c in rows]; mn, mx = min(ys + [n['prev']]), max(ys + [n['prev']]); W, H = 860, 340
        pt = lambda i, y: (20 + W * i / max(1, len(ys) - 1), 30 + H * (1 - (y - mn) / max(1e-6, mx - mn)))
        d = 'M' + ' L'.join(f"{x:.1f} {y:.1f}" for x, y in (pt(i, v) for i, v in enumerate(ys))); py = pt(0, n['prev'])[1]
        col = '#0a9b55' if up else '#e2334b'
        chart = (f'<svg width="100%" viewBox="0 0 900 400"><line x1="20" y1="{py:.1f}" x2="880" y2="{py:.1f}" stroke="#cfd5ea" stroke-width="4" stroke-dasharray="14 12"/>'
                 f'<text x="24" y="{py - 12:.1f}" font-size="26" fill="#8a92a8">Kal ka close</text><path data-draw="0.3" data-len="3000" d="{d}" fill="none" stroke="{col}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<text x="24" y="392" font-size="24" fill="#8a92a8">9:15</text><text x="800" y="392" font-size="24" fill="#8a92a8">3:30</text></svg>')
        first = ys[0] - n['prev']
        opening = f"सुबह Nifty {pts(first)} {'ऊपर' if first >= 0 else 'नीचे'} खुला," if abs(first) >= 20 else "सुबह Nifty लगभग सपाट खुला,"
        rng = max(ys) - min(ys)
        add(f"{opening} और दिन भर में करीब {pts(rng)} का उतार चढ़ाव देखा। ग्राफ़ में देखो पूरा दिन कैसे बीता।",
            f'<div class="tag" data-pop="0.1">⏱️ DIN BHAR KI CHAAL</div><div class="card" data-pop="0.2">{chart}<div class="note" style="text-align:center">Nifty 50 · 5-minute chart</div></div>'
            f'<div class="row" style="gap:20px"><div class="chip" data-pop="1.4">🔝 {ind(max(ys))}</div><div class="chip" data-pop="1.8">🔻 {ind(min(ys))}</div></div>')
    except Exception as e: print('intraday fail', e)
    card.n = 0; c1 = card('SENSEX', f'<span data-count="{round(s["last"])}" data-at="0.3"></span>', (s['chg'], f"{abs(s['pct']):.2f}%"), f"{'+' if s['chg'] >= 0 else '−'}{ind(abs(round(s['chg'])))} points")
    card.n = 1; c2 = card('NIFTY 50', f'<span data-count="{round(n["last"])}" data-at="1.2"></span>', (n['chg'], f"{abs(n['pct']):.2f}%"), f"{'+' if n['chg'] >= 0 else '−'}{ind(abs(round(n['chg'])))} points")
    add(f"Closing देखो: Sensex {pts(s['chg'])} {hi_dir(s['chg'])} {ind(round(s['last']))} पर, और Nifty {pts(n['chg'])} {hi_dir(n['chg'])} {ind(round(n['last']))} पर बंद हुआ।",
        f'<div class="tag" data-pop="0.1">🔔 CLOSING BELL</div>{c1}{c2}')
    if b:
        rel = 'Nifty से ज़्यादा मज़बूत रहा' if b['pct'] > n['pct'] + 0.15 else 'Nifty से कमज़ोर रहा' if b['pct'] < n['pct'] - 0.15 else 'लगभग Nifty के साथ चला'
        card.n = 0; cb = card('🏦 BANK NIFTY', f'<span data-count="{round(b["last"])}" data-at="0.3"></span>', (b['chg'], f"{abs(b['pct']):.2f}%"))
        add(f"Bank Nifty आज {pts(b['chg'])} {hi_dir(b['chg'])} {ind(round(b['last']))} पर रहा, यानी bank shares का दिन {rel}।",
            f'<div class="tag" data-pop="0.1">🏦 BANKING</div>{cb}<div class="card" data-pop="1.2" style="text-align:center"><div class="lbl">Bank Nifty vs Nifty</div><div class="val" style="font-size:60px">{b["pct"]:+.2f}% <span style="color:#9aa">vs</span> {n["pct"]:+.2f}%</div></div>')
    g, c, u = Q.get('gold'), Q.get('crude'), Q.get('usd')
    if g and c:
        card.n = 0; cg = card('🪙 Gold (international)', f'$<span data-count="{round(g["last"])}" data-at="0.3"></span>', (g['chg'], f"{abs(g['pct']):.1f}%"), 'per ounce')
        card.n = 1; cc = card('🛢️ Brent Crude', f'$<span data-count="{c["last"]:.2f}" data-dec="2" data-at="1.2"></span>', (c['chg'], f"{abs(c['pct']):.1f}%"), 'per barrel')
        usd = f" Dollar के मुकाबले रुपया {u['last']:.2f} के आसपास है।" if u else ''
        add(f"दुनिया के market में सोना {abs(g['pct']):.1f} प्रतिशत {'ऊपर' if g['chg'] >= 0 else 'नीचे'}, {round(g['last'])} dollar पर, और Brent crude {c['last']:.0f} dollar के पास है।{usd}",
            f'<div class="tag" data-pop="0.1">🪙 GOLD · 🛢️ CRUDE</div>{cg}{cc}' + (f'<div class="chip" data-pop="2.2">💱 1$ = ₹{u["last"]:.2f}</div>' if u else ''))
    add(f"आज की सीख: {L['p'][0]}", f'<div class="tag" data-pop="0.1">💡 AAJ KI SEEKH</div><div style="font-size:140px" data-pulse>{L["e"]}</div><div class="card" data-pop="0.4" style="text-align:center"><div class="big" style="font-size:60px">{L["t"]}</div><div class="lbl" style="margin-top:16px">{L["k"]}</div></div>')
    title = f"आज Market में {title_word}! Nifty {ind(round(n['last']))} ({n['pct']:+.2f}%) | {date_s}"
    yt = f"Aaj Market {'Upar' if up else 'Neeche'}: Nifty {ind(round(n['last']))} ({n['pct']:+.2f}%), Sensex {s['chg']:+.0f} | {date_s} #shorts #sharemarket #nifty"
else:
    add(L['q'], f'<div class="tag" data-pop="0.1">📚 MARKET KI PAATHSHALA</div><div style="font-size:170px" data-pulse>{L["e"]}</div><div class="big" style="font-size:78px">{L["t"]}</div>')
    for i, (p, v) in enumerate(zip(L['p'], L['v'])):
        em, _, txt = v.partition(' ')
        add(p, f'<div class="tag" data-pop="0.1">POINT {i + 1} / 3</div><div style="font-size:160px" data-pop="0.2">{em}</div><div class="card" data-pop="0.5" style="text-align:center"><div class="big" style="font-size:64px">{txt}</div></div>')
    n, s = Q.get('nifty'), Q.get('sensex')
    if n and s:
        card.n = 0; c1 = card('NIFTY 50 · last close', f'<span data-count="{round(n["last"])}" data-at="0.3"></span>', (n['chg'], f"{abs(n['pct']):.2f}%"))
        card.n = 1; c2 = card('SENSEX · last close', f'<span data-count="{round(s["last"])}" data-at="1.2"></span>', (s['chg'], f"{abs(s['pct']):.2f}%"))
        add(f"और याद रखो, पिछले trading दिन Nifty {ind(round(n['last']))} पर, {abs(n['pct']):.2f} प्रतिशत {'ऊपर' if n['chg'] >= 0 else 'नीचे'} बंद हुआ था।", f'<div class="tag" data-pop="0.1">📊 PICHHLA CLOSE</div>{c1}{c2}')
    add(rnd.choice(["तो आज की यह बात याद रखना, और कोई सवाल हो तो comment में पूछो!", "बस यही एक बात याद रखो, और अपने दोस्तों को भी बताओ!"]), f'<div class="tag" data-pop="0.1">💡 YAAD RAKHO</div><div style="font-size:140px" data-pulse>💡</div><div class="card" data-pop="0.3" style="text-align:center"><div class="big" style="font-size:62px">{L["k"]}</div></div>')
    title = f"{L['t']} | Market ki Paathshala #{ep} 📚"
    yt = f"{L['t']} | Share Market Basics in Hindi #shorts #sharemarket #nifty #stockmarket"
add(rnd.choice(["रोज़ ऐसे ही आसान भाषा में market समझने के लिए follow करो! यह video सिर्फ़ जानकारी के लिए है, निवेश की सलाह नहीं।",
                "Market को आसान भाषा में रोज़ समझना है, तो अभी follow करो! यह सिर्फ़ शिक्षा के लिए है, निवेश सलाह नहीं।"]),
    '<div style="font-size:150px" data-pulse>🔔</div><div class="big">Roz ka market<br><span class="grad">aasaan bhasha mein</span></div><div class="chip" data-pop="0.6" style="font-size:52px;background:linear-gradient(90deg,#ff3d77,#7b5cff);color:#fff">FOLLOW karo ➕</div><div class="note" data-pop="1.0">Educational only · Not investment advice</div>')
tags = '#sharemarket #nifty #sensex #banknifty #stockmarketindia #trading #investing #marketupdate'
cap = f"{title}\n\n{'Nifty, Sensex, Bank Nifty, Gold aur Crude ka aaj ka poora haal — 60 second mein 📊' if role == 'close' else 'Share market ki basic baatein aasaan Hindi mein 📚'}\nRoz subah 10 baje aur shaam 7 baje naya video 🔔\n\n⚠️ Sirf educational, nivesh salah nahi. SEBI registered advisor nahi.\n\n{tags}"
json.dump(lines, open(os.path.join(out, 'lines.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(out, 'scenes.js'), 'w', encoding='utf-8').write('module.exports = ' + json.dumps({'date': date_s, 'variant': ep % 4 + 1, 'scenes': scenes}, ensure_ascii=False) + ';\n')
json.dump({'role': role, 'title': title[:100], 'yt_title': yt[:100], 'caption': cap, 'hashtags': tags.split()[:5]}, open(os.path.join(out, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(role, len(lines), 'lines |', title)
