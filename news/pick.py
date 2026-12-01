"""Pick candidate headlines for the bulletin: up to 8 for the home town, 4 per other town, 6 big Punjab ones.
python3 news/pick.py items.json "Town1,Town2,..." N OUT.json"""
import sys, json
it = json.load(open(sys.argv[1])); towns = [t.strip() for t in sys.argv[2].split(',') if t.strip()]; n = int(sys.argv[3])
HI = {'bathinda': 'बठिंडा', 'mansa': 'मानसा', 'sangrur': 'संगरूर', 'barnala': 'बरनाला', 'ludhiana': 'लुधियाना', 'patiala': 'पटियाला', 'ambala': 'अंबाला', 'maur': 'मौड़',
      'rampura': 'रामपुरा', 'rama': 'रामा', 'goniana': 'गोनियाना', 'talwandi': 'तलवंडी', 'bhucho': 'भुच्चो', 'punjab': 'पंजाब'}
def ok(tw, x):
    k = tw.split()[0].lower(); txt = (x['title'] + ' ' + x['snippet']).lower(); return k in txt or HI.get(k, '###') in txt
pick = []
for i, tw in enumerate(towns):
    lim = 8 if i == 0 else (6 if tw.lower() == 'punjab' else 4)
    got = [x for x in it if x['city'] == tw and ok(tw, x)][:lim]
    if tw.lower() == 'punjab':
        for x in got: x['city'] = 'Punjab'
    pick += got
json.dump({'items': pick[:45], 'region': ', '.join(towns), 'n': n}, open(sys.argv[4], 'w'), ensure_ascii=False); print(len(pick), 'picked')
