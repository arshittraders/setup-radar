"""python3 facts/build.py IDX OUTDIR  → OUTDIR/{lines.json, img.json, spec.json, meta.json} from facts/bank.json[IDX % len]"""
import json, sys, os
B = json.load(open('facts/bank.json')); i = int(sys.argv[1]) % len(B); D = sys.argv[2]; os.makedirs(D, exist_ok=True)
f = B[i]; t = f['t']
OUTRO = ("कमेंट में बताओ — क्या आपको ये पता था? और ऐसे ही दिमाग़ हिला देने वाले फैक्ट्स के लिए, फैक्ट सूत्र को फॉलो करो!", "Comment karo — *pata tha?* Follow karo *Fact Sutra!*")
lines, imgs, sc = [], [], []
for k, (hi, head, cap, prompt) in enumerate(f['L']):
    lines.append(hi); out = f'{D}/img-{k + 1}.png'
    imgs.append({'out': out, 'aspect': '1:1', 'prompt': prompt + ', highly detailed, vivid colors, no text, no watermark, no human faces'})
    sc.append({'line': k, 'img': os.path.abspath(out), 'head': head, 'cap': cap})
lines.append(OUTRO[0]); sc.append({'line': len(lines) - 1, 'type': 'end', 'img': os.path.abspath(f'{D}/img-1.png'), 'cap': OUTRO[1]})
json.dump(lines, open(f'{D}/lines.json', 'w'), ensure_ascii=False)
json.dump(imgs, open(f'{D}/img.json', 'w'))
json.dump({'voice': os.path.abspath(f'{D}/vo.mp3'), 'segs': os.path.abspath(f'{D}/vo-segs.json'), 'brand': 'FACT SUTRA', 'seed': i + 11,
           'end': {'a': 'PATA THA?', 'b': 'FOLLOW KARO'}, 'scenes': sc}, open(f'{D}/spec.json', 'w'), ensure_ascii=False)
tags = ['#facts', '#hindifacts', '#amazingfacts', '#factsinhindi', '#' + t]
json.dump({'yt_title': f"{f['yt']} #facts #shorts"[:95], 'title': f['yt'][:60],
           'caption': f"{f['yt']}\nKya aapko ye pata tha? Comment mein batao 👇\n\nRoz naye mazedaar facts — Follow karo Fact Sutra!\n\n" + ' '.join(tags + ['#shorts']),
           'hashtags': tags[:3], 'fact': t, 'fact_idx': i}, open(f'{D}/meta.json', 'w'), ensure_ascii=False)
print('built', i, t)
