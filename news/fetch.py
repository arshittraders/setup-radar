"""Local news headlines (last ~30 h) from Google News RSS, one query per town.
python3 news/fetch.py "Bathinda,Mansa,..." OUT.json"""
import sys, json, re, html, urllib.request, urllib.parse, email.utils, time
import xml.etree.ElementTree as ET
towns = [t.strip() for t in sys.argv[1].split(',') if t.strip()]; out = []; seen = set(); now = time.time()
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (KiwtechNewsBot)'})
    return urllib.request.urlopen(req, timeout=25).read()
for town in towns:
    for hl, gl, ce in (('hi', 'IN', 'IN:hi'), ('en-IN', 'IN', 'IN:en')):
        q = f'"{town}" when:1d'; url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': hl, 'gl': gl, 'ceid': ce})
        try: root = ET.fromstring(get(url))
        except Exception as e: print('fail', town, hl, e, file=sys.stderr); continue
        for it in root.iter('item'):
            t = html.unescape(it.findtext('title') or ''); src = it.findtext('source') or ''; d = it.findtext('pubDate') or ''
            try: age = (now - email.utils.parsedate_to_datetime(d).timestamp()) / 3600
            except Exception: age = 0
            if age > 30: continue
            t = re.sub(r'\s+-\s+[^-]+$', '', t).strip(); key = re.sub(r'\W+', '', t.lower())[:60]
            if key in seen: continue
            seen.add(key); desc = re.sub('<[^>]+>', ' ', html.unescape(it.findtext('description') or '')); desc = re.sub(r'\s+', ' ', desc).strip()
            out.append({'city': town, 'title': t, 'snippet': desc[:300], 'source': src, 'date': d, 'age_h': round(age, 1)})
        time.sleep(1)
out.sort(key=lambda x: x['age_h'])
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1); print(len(out), 'items')
