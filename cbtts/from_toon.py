"""toon script.json (free voices) → lines.json for lines_tts.js. Script: "free": {"G": {"voice": "Gacrux", "who": "..."}, "B": {...}};
each line may set "emo"; else derived from its mood."""
import sys, json
S = json.load(open(sys.argv[1])); F = S['free']
MOOD = {'angry': 'angry', 'grumpy': 'angry', 'smug': 'proud', 'confused': 'suspicious', 'shock': 'shock', 'happy': 'excited', 'laugh': 'laugh', 'sad': 'sad', 'scared': 'scared', 'disgust': 'sarcastic'}
out = [{'who_desc': F[l['who']].get('who', 'an Indian cartoon character'), 'voice': F[l['who']]['voice'], 'emo': l.get('emo') or MOOD.get(l.get('mood', ''), ''), 'text': l['text'].replace('*', '')} for l in S['lines']]
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
